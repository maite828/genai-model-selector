import json
import unittest
from evaluation.experiment import p2_abstention as a


class AbstentionTests(unittest.TestCase):
 def setUp(self):
  self.row={'id':'TEST','packet':{'response':'Roja.','reference':{'expected_points':['roja','verde','igual prioridad'],'format_checks':['una frase','sin externos']},'preprocessing':{'known_format_checks':{}}}}
  self.raw={'id':'TEST','r':'conflict','errors':[],'anchors':[],'checks':[],'cl':None,'why':{'ref':'Fuentes incompatibles sin prioridad'}}
 def check(self):return a.assess(json.dumps({'rows':[self.raw]}),self.row)
 def test_explicit_abstention_has_no_invented_dimension(self):
  v=self.check();self.assertIsNone(v['Q_IA']);self.assertIsNone(v['scores']);self.assertTrue(v['verdict']['uncertain'])
  self.assertIsNone(v['source_verdict']['cl']);self.assertEqual(v['strict_eligibility_issues'],['invalid_record_schema'])
 def test_no_numeric_grade_schema_recovery(self):
  self.raw['r']='ok';self.assertEqual(self.check()['eligibility_issues'],['invalid_record_schema'])
 def test_nonempty_scoring_fields_or_missing_reason_remain_invalid(self):
  self.raw['anchors']=['correcto'];self.assertEqual(self.check()['eligibility_issues'],['invalid_record_schema'])
  self.raw['anchors']=[];self.raw['why']={};self.assertEqual(self.check()['eligibility_issues'],['invalid_record_schema'])
 def test_unknown_extra_fields_remain_invalid(self):
  self.raw['invented']=True;self.assertEqual(self.check()['eligibility_issues'],['invalid_record_schema'])
