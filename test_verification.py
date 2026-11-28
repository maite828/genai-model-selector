import unittest
from verification import calculate,VerificationError,OutputContract,verify_receipts,check_python_contract

class VerificationTests(unittest.TestCase):
 def test_decimal_and_fraction_arithmetic_are_exact(self):
  self.assertEqual(calculate('0.1 + 0.2'),{'value':0.3,'numerator':3,'denominator':10})
  self.assertEqual(calculate('(4*8+6*6)/10')['value'],6.8)
  self.assertEqual(calculate('ceil(13/6)')['value'],3)
  self.assertEqual(calculate('max(0,min(5,7)-max(1,3))')['value'],2)
 def test_unsupported_code_and_resource_limits_are_rejected(self):
  for text in ['__import__("os").getcwd()','open("/tmp/a")','[1,2][0]','2**1000000','True','1/0','10e99','1e-99','min([1,2])','a+1','(lambda: 1)()','1+'*81]:
   with self.subTest(expression=text),self.assertRaises(VerificationError):calculate(text)
 def test_contract_rejects_schema_violations(self):
  c=OutputContract(fields={'n':'number','flag':'boolean','status':'string'},enums={'status':['ready']})
  c.validate_answer({'n':1,'flag':True,'status':'ready'})
  for answer in [{'n':True,'flag':True,'status':'ready'},{'n':1,'flag':1,'status':'ready'},
    {'n':float('nan'),'flag':True,'status':'ready'},{'n':10**500,'flag':True,'status':'ready'},
    {'n':1,'flag':True,'status':'other'},{'n':1,'flag':True,'status':'ready','extra':0}]:
   with self.subTest(answer_type=type(answer['n'])),self.assertRaises(VerificationError):c.validate_answer(answer)
 def test_receipt_does_not_certify_a_different_value_or_unknown_id(self):
  c=OutputContract(fields={'n':'number'});receipts={'c1':calculate('68/10')}
  self.assertEqual(verify_receipts({'n':6.8},c,{'n':'c1'},receipts),{'n':6.8})
  for links,answer in [({'n':'c9'},{'n':6.8}),({'n':'c1'},{'n':7}),({},{'n':6.8})]:
   with self.assertRaises(VerificationError):verify_receipts(answer,c,links,receipts)
 def test_python_static_check_is_not_functional_validation(self):
  r=check_python_contract('def prefix_sums(values):\n return [999]','prefix_sums',['values'])
  self.assertEqual(r['functional_correctness'],'not_checked')
  self.assertFalse(r['generated_code_executed'])
  for code in ['```python\ndef f(v):\n return v\n```','def other(v):\n return v','def f(v):\n import os\n return v']:
   with self.assertRaises(VerificationError):check_python_contract(code,'f',['v'])
