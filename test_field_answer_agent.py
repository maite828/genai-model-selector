import unittest,httpx
from field_answer_agent import answer_with_bound_fields
from verification import OutputContract

class FieldAnswerTests(unittest.IsolatedAsyncioTestCase):
 def transport(self,calls):
  pending=list(calls)
  def handler(request):
   if request.url.path=='/api/tags':return httpx.Response(200,json={'models':[{'name':'qwen2.5:latest','digest':'fixed'}]})
   if request.url.path=='/api/show':return httpx.Response(200,json={'capabilities':['tools']})
   n,args=pending.pop(0)
   return httpx.Response(200,json={'done':True,'done_reason':'stop','prompt_eval_count':20,'eval_count':10,
    'message':{'role':'assistant','tool_calls':[{'function':{'name':n,'arguments':args}}]}})
  return httpx.MockTransport(handler)
 async def test_numbers_come_from_calculator_not_model_value_copy(self):
  answer,trace=await answer_with_bound_fields('Task',OutputContract(fields={'sum':'integer','mean':'number'}),
   transport=self.transport([('submit_calculations',{'sum':'35+27','mean':'(35+27)/8'})]))
  self.assertEqual(answer,{'sum':62,'mean':7.75});self.assertEqual(trace['inference_attempts'],1)
  self.assertEqual(trace['semantic_validation'],'not_performed')
 async def test_unknown_fields_are_rejected_then_can_be_corrected(self):
  answer,trace=await answer_with_bound_fields('Task',OutputContract(fields={'n':'integer'}),transport=self.transport([
   ('submit_calculations',{'extra':'1'}),('submit_calculations',{'n':'3+4'})]))
  self.assertEqual(answer,{'n':7});self.assertEqual(trace['steps'][0]['validation_errors'],['field_keys_mismatch'])
 async def test_numeric_fields_cannot_be_overwritten_by_submit_fields(self):
  answer,trace=await answer_with_bound_fields('Task',OutputContract(fields={'n':'integer','name':'string'}),transport=self.transport([
   ('submit_calculations',{'n':'3+4'}),('submit_fields',{'name':'x','n':999}),('submit_fields',{'name':'x'})]))
  self.assertEqual(answer,{'n':7,'name':'x'});self.assertEqual(trace['steps'][1]['validation_errors'],['field_keys_mismatch'])
 async def test_wrong_formula_remains_semantically_wrong_despite_valid_contract(self):
  answer,trace=await answer_with_bound_fields('Compute 3+4',OutputContract(fields={'n':'integer'}),transport=self.transport([
   ('submit_calculations',{'n':'3*4'})]))
  self.assertEqual(answer,{'n':12});self.assertEqual(trace['semantic_validation'],'not_performed')
