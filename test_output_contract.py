import json,unittest
from unittest.mock import patch
from pydantic import ValidationError
from router import RouteRequest,route
from execution import InvalidOutput,validate_output,execute_local,ExecutionPolicy
from verification import OutputContract
import test_execution
from test_execution import response

class ContractBoundaryTests(unittest.TestCase):
 def test_contract_requires_json_and_is_not_persisted_with_private_enums(self):
  c=OutputContract(fields={'private_column':'string'},enums={'private_column':['private_enum_value']})
  with self.assertRaises(ValidationError):RouteRequest(prompt='x',output_contract=c)
  r=route(RouteRequest(prompt='x',expected_format='json',output_contract=c))
  self.assertNotIn('private_column',json.dumps(r));self.assertNotIn('private_enum_value',json.dumps(r))
  self.assertEqual(r['constraints']['output_contract']['field_count'],1)
 def test_shape_checks_do_not_claim_semantic_truth(self):
  c=OutputContract(fields={'n':'integer'});base={'done':True,'done_reason':'stop'}
  self.assertEqual(validate_output({**base,'response':'{"n":999}'},'json',c),'{"n":999}')
  for text in ['{"n":true}','{"n":"7"}','{"wrong":7}','{"n":7,"extra":0}']:
   with self.assertRaisesRegex(InvalidOutput,'output_contract_mismatch'):validate_output({**base,'response':text},'json',c)

class ContractExecutionTests(unittest.IsolatedAsyncioTestCase):
 async def test_bad_schema_falls_back_and_schema_content_stays_out_of_trace(self):
  request=RouteRequest(prompt='private',profile='cost',expected_format='json',output_contract=OutputContract(fields={'private_column':'integer'}))
  result=route(request)
  helper=test_execution.ExecutionTests();client,ctx=helper.client([response({'done':True,'done_reason':'stop','response':'{"wrong":7}'}),
             response({'done':True,'done_reason':'stop','response':'{"private_column":7}'})])
  with patch('execution.httpx.AsyncClient',return_value=ctx):
   text,status=await execute_local(result,request,{'local-small':'small','local-large':'large'},'http://127.0.0.1:11434',ExecutionPolicy())
  self.assertEqual(status,200);self.assertTrue(result['execution']['fallback_used'])
  self.assertEqual(result['execution']['attempts'][0]['reason'],'output_contract_mismatch')
  self.assertNotIn('private_column',json.dumps(result));self.assertNotIn(text,json.dumps(result))
  generation=[c.kwargs['json'] for c in client.post.call_args_list if c.args[0].endswith('/api/generate')]
  self.assertEqual(generation[0]['format']['properties']['private_column'],{'type':'integer'})
  self.assertEqual(result['execution']['semantic_validation'],'not_performed')

class ExternalContractTests(unittest.IsolatedAsyncioTestCase):
 async def test_remote_response_is_checked_without_retry_or_schema_persistence(self):
  import os,tempfile
  from pathlib import Path
  import httpx,test_external
  import external
  catalogue,config,request=test_external.fixtures()
  request=request.model_copy(update={'expected_format':'json','output_contract':OutputContract(fields={'private_column':'integer'})})
  result=route(request,catalogue);calls=[];real_client=httpx.AsyncClient
  def handler(req):
   calls.append(req)
   return httpx.Response(200,json=test_external.completion(choices=[{'finish_reason':'stop','message':{'role':'assistant','content':'{"wrong":7}'}}]))
  with tempfile.TemporaryDirectory() as directory,patch.dict(os.environ,{'TFM_TEST_EXTERNAL_KEY':'synthetic-test-key'}),patch('external.httpx.AsyncClient',side_effect=lambda **kw:real_client(transport=httpx.MockTransport(handler),**kw)):
   text,status=await external.execute_external(result,request,config,catalogue,Path(directory)/'ledger.sqlite')
  self.assertEqual(status,502);self.assertIsNone(text);self.assertEqual(len(calls),1)
  self.assertEqual(result['execution']['reason'],'output_contract_mismatch')
  self.assertNotIn('private_column',json.dumps(result));self.assertNotIn('synthetic-test-key',json.dumps(result))
