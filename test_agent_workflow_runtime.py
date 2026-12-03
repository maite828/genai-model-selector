"""Current safeguards: no generator in previews or source-less summaries."""
import unittest
from unittest.mock import AsyncMock,patch
import httpx
import agent_workflow_runtime as runtime
from agent_workflow import WorkflowRequest
from catalogue import load_catalogue
from external import load_external
from router import RouteRequest

BASE=load_catalogue('config/catalogue.empirical.json')
ACTIVE=load_external('config/external.json')
BINDINGS={'local-small':'llama3.2:latest','local-large':'qwen2.5:latest'}
INVENTORY=[{'id':'ollama:'+m,'provider':'Ollama','model':m,'location':'local','blockers':[]} for m in BINDINGS.values()]
def tool(n):return {'function':{'name':n,'arguments':{'scope':'current'}}}
def transport(names):
 def handle(req):
  if req.url.path=='/api/tags':data={'models':[{'name':'qwen2.5:latest','digest':'controlled'}]}
  elif req.url.path=='/api/show':data={'capabilities':['tools']}
  else:data={'done':True,'done_reason':'stop','prompt_eval_count':10,'eval_count':10,'message':{'role':'assistant','tool_calls':[tool(n) for n in names]}}
  return httpx.Response(200,json=data)
 return httpx.MockTransport(handle)

class InputTests(unittest.IsolatedAsyncioTestCase):
 async def test_missing_attachment_is_clarified_without_analyst_or_content_in_trace(self):
  req=RouteRequest(prompt='Resume el documento adjunto.',privacy='sensitive',max_cost=0)
  with patch.object(runtime,'original_analyze',new=AsyncMock()) as analyst:
   effective,record,reason=await runtime.analyze_with_agent(req,task_mode='automatic')
  self.assertIs(effective,req);self.assertEqual(reason,'missing_requirements');analyst.assert_not_awaited()
  self.assertEqual(record['network_scope'],'no_model_call');self.assertNotIn(req.prompt,str(record))
 async def test_supplied_source_delegates_unchanged(self):
  req=RouteRequest(prompt='Resume este texto: El equipo publicó su código.')
  with patch.object(runtime,'original_analyze',new=AsyncMock(return_value='delegated')) as analyst:
   self.assertEqual(await runtime.analyze_with_agent(req,task_mode='declared'),'delegated')
  self.assertIs(analyst.await_args.args[0],req)
 def test_bare_reference_variants_are_guarded(self):
  for prompt in ['Resume el PDF adjunto.','Summarize the attached document.','Summarize the document attached.','Haz un resumen de el archivo anterior.']:
   # The second English form uses a pre-nominal adjective; it must also be recognized.
   self.assertTrue(runtime.missing_source(RouteRequest(prompt=prompt)),prompt)
 def test_source_or_creation_is_not_mistaken_for_missing_input(self):
  for prompt in ['Resume el documento adjunto: el consumo cayó un 2 %.','Escribe un documento sobre resúmenes.','Explain how to summarize a document.']:
   self.assertFalse(runtime.missing_source(RouteRequest(prompt=prompt)),prompt)

class FlowTests(unittest.IsolatedAsyncioTestCase):
 async def run_case(self,execute=True,min_quality=0,execution=None):
  req=RouteRequest(prompt='Escribe una función de Python que sume dos enteros.',task='code',analysis_mode='agent',min_quality=min_quality)
  sender=AsyncMock(return_value=execution or ({'execution':{'status':'completed'}},'def suma(a,b): return a+b',200))
  with patch.object(runtime,'analyze_with_agent',new=AsyncMock(return_value=(req,{'status':'completed'},None))),patch.object(runtime,'execute_direct',new=sender):
   out=await runtime.run_workflow(WorkflowRequest(request=req,execute=execute),ACTIVE,BINDINGS,'unused',base=BASE,inventory=INVENTORY,transport=transport(runtime.NAMES))
  return out,sender
 async def test_preview_stops_after_ranking_even_if_same_batch_requests_execution(self):
  (record,text,status),sender=await self.run_case(False)
  self.assertEqual(status,200);self.assertEqual(record['workflow']['status'],'selected');self.assertIsNone(text);sender.assert_not_awaited()
  self.assertEqual(record['workflow']['finalization'],'deterministic_preview_after_authorized_ranking')
  self.assertEqual(record['workflow']['steps'][0]['tools'],['analyze_request','inspect_candidates','rank_candidates'])
 async def test_preview_without_admissible_candidate_abstains(self):
  (record,_,_),sender=await self.run_case(False,min_quality=1)
  self.assertEqual(record['workflow']['status'],'abstained');sender.assert_not_awaited()
 async def test_generation_remains_single_and_semantically_unverified(self):
  (record,_,status),sender=await self.run_case()
  self.assertEqual(status,200);self.assertEqual(sender.await_count,1);self.assertFalse(record['workflow']['semantic_quality_verified'])
 async def test_unknown_generator_outcome_is_not_replayed(self):
  (record,_,status),sender=await self.run_case(execution=({'execution':{'status':'failed','reason':'timeout','outcome_unknown':True}},None,504))
  self.assertEqual(status,409);self.assertEqual(sender.await_count,1);self.assertTrue(record['execution']['outcome_unknown'])
