import unittest
from evaluation.experiment import reasoning_resolution as r

class TimeRepresentationTests(unittest.TestCase):
 def packet(self,response):
  return {'assignment_id':'P1-R17-A','response_sha256':'test-only','response':response,'case':{'id':'P1-R17','expected_json':{'dia_en_b':'martes','hora_en_b':'03:30'}}}
 def annotation(self):return {'assignment_id':'P1-R17-A','response_sha256':'test-only','uncertain':False,'c':0,'cl':3,'critical_error':True,'quote':'22','reason':'22 is not 03:30 under the time arithmetic.','clarity_reason':'Legible.'}
 def test_numeric_delivery_does_not_turn_the_wrong_hour_into_a_correct_answer(self):
  result=r.assess(self.packet('{"dia_en_b":5,"hora_en_b":22}'),self.annotation())
  self.assertEqual(result['verdict'],{'c':0,'cov':3,'i':3,'cl':3,'critical_error':True});self.assertEqual(result['Q_IA'],.5)
 def test_type_ambiguity_accepts_both_forms_but_not_missing_or_container_values(self):
  self.assertTrue(r.r17_delivery('{"dia_en_b":"martes","hora_en_b":"03:30"}')['exact_keys_and_delivery_types'])
  self.assertTrue(r.r17_delivery('{"dia_en_b":2,"hora_en_b":3.5}')['exact_keys_and_delivery_types'])
  for text in ['{}','{"dia_en_b":[],"hora_en_b":22}','not JSON','{"dia_en_b":true,"hora_en_b":22}']:
   self.assertFalse(r.r17_delivery(text)['exact_keys_and_delivery_types'])
 def test_other_case_typing_rules_are_not_relaxed(self):
  packet=self.packet('{"dia_en_b":5,"hora_en_b":22}');packet['case']['id']='OTHER'
  self.assertEqual(r.assess(packet,self.annotation())['verdict']['cov'],0)
 def test_an_explicit_unresolved_annotation_still_remains_unknown(self):
  a=self.annotation();a.update(uncertain=True,reason='Other ambiguity remains.')
  self.assertIsNone(r.assess(self.packet('{"dia_en_b":5,"hora_en_b":22}'),a)['Q_IA'])
