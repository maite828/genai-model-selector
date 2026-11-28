import json,unittest
import httpx
from answer_agent import answer_with_tools,AnswerPolicy
from verification import OutputContract

class AnswerAgentTests(unittest.IsolatedAsyncioTestCase):
 def transport(self,responses,*,remote=False):
  pending=list(responses)
  def handler(request):
   self.assertEqual(request.url.host,'127.0.0.1')
   if request.url.path=='/api/tags':return httpx.Response(200,json={'models':[{'name':'qwen2.5:latest','digest':'fixed',**({'remote_host':'remote'} if remote else {})}]})
   if request.url.path=='/api/show':return httpx.Response(200,json={'capabilities':['tools']})
   self.assertEqual(request.url.path,'/api/chat')
   return httpx.Response(200,json=pending.pop(0))
  return httpx.MockTransport(handler)
 def reply(self,*calls,done=True,reason='stop'):
  return {'done':done,'done_reason':reason,'prompt_eval_count':20,'eval_count':10,
          'message':{'role':'assistant','content':'','tool_calls':[{'function':{'name':n,'arguments':a}} for n,a in calls]}}
 async def test_native_tools_and_metadata_only_trace(self):
  transport=self.transport([self.reply(('calculate',{'expression':'68/10'})),
    self.reply(('submit_answer',{'answer':{'n':6.8},'receipts':{'n':'c1'}}))])
  result,trace=await answer_with_tools('private synthetic request',OutputContract(fields={'n':'number'}),transport=transport)
  self.assertEqual(result,{'n':6.8});self.assertEqual(trace['status'],'completed')
  self.assertEqual(trace['input_tokens'],40);self.assertEqual(trace['output_tokens'],20)
  self.assertEqual(trace['semantic_validation'],'not_performed')
  for secret in ['private synthetic request','68/10']:
   self.assertNotIn(secret,json.dumps(trace))
  def check_keys(obj):
   if isinstance(obj,dict):
    self.assertFalse(set(obj)&{'answer','response','expression','arguments','content','prompt'})
    for value in obj.values():check_keys(value)
   elif isinstance(obj,list):
    for value in obj:check_keys(value)
  check_keys(trace)
 async def test_wrong_receipt_is_observed_and_can_be_corrected_without_relaxation(self):
  transport=self.transport([self.reply(('calculate',{'expression':'3+4'})),
   self.reply(('submit_answer',{'answer':{'n':8},'receipts':{'n':'c1'}})),
   self.reply(('submit_answer',{'answer':{'n':7},'receipts':{'n':'c1'}}))])
  result,trace=await answer_with_tools('Task',OutputContract(fields={'n':'integer'}),transport=transport)
  self.assertEqual(result,{'n':7});self.assertEqual(trace['inference_attempts'],3)
  self.assertEqual(trace['steps'][1]['validation_errors'],['receipt_value_mismatch'])
 async def test_remote_backed_model_blocked_before_inference(self):
  result,trace=await answer_with_tools('Task',OutputContract(fields={'n':'integer'}),transport=self.transport([],remote=True))
  self.assertIsNone(result);self.assertEqual(trace['inference_attempts'],0)
 async def test_truncation_retains_usage_and_does_not_produce_answer(self):
  result,trace=await answer_with_tools('Task',OutputContract(fields={'n':'integer'}),transport=self.transport([self.reply(reason='length')]))
  self.assertIsNone(result);self.assertEqual(trace['output_tokens'],10);self.assertTrue(trace['usage_complete'])
 async def test_unknown_tool_cannot_be_executed(self):
  result,trace=await answer_with_tools('Task',OutputContract(fields={'n':'integer'}),transport=self.transport([self.reply(('run_python',{'code':'print(1)'}))]))
  self.assertIsNone(result);self.assertEqual(trace['reason'],'unknown_tool')
 async def test_incomplete_response_stops_without_retry(self):
  result,trace=await answer_with_tools('Task',OutputContract(fields={'n':'integer'}),transport=self.transport([self.reply(done=False)]))
  self.assertIsNone(result);self.assertTrue(trace['outcome_unknown']);self.assertEqual(trace['inference_attempts'],1)
 async def test_arithmetic_receipt_is_not_a_semantic_proof(self):
  transport=self.transport([self.reply(('calculate',{'expression':'1+1'})),
    self.reply(('submit_answer',{'answer':{'n':2},'receipts':{'n':'c1'}}))])
  result,trace=await answer_with_tools('What is 3+4?',OutputContract(fields={'n':'integer'}),transport=transport)
  self.assertEqual(result,{'n':2});self.assertEqual(trace['semantic_validation'],'not_performed')
