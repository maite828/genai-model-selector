import copy
import unittest
from evaluation.experiment import p3_policy as p


class FrozenDecisionTests(unittest.TestCase):
 def setUp(self):
  self.policy={'frozen_rules':{'main_profile':{'quality':.5,'cost':.5,'emissions':0},'minimum_reference_quality':.6,'request_budget_eur':.02},
   'diagnostic':{'summary':{'enabled_for_P3':True}},'normalization':{'summary':{'quality':{'min':.7,'max':.9},'cost':{'min':0,'max':.01}}}}
  self.cat={'models':[{'id':'a','location':'local','quality':{'summary':.7},'eur_per_1k':.001},
                     {'id':'b','location':'local','quality':{'summary':.9},'eur_per_1k':.01}]}
 def call(self):return p.select('Solicitud ficticia','summary','public',self.policy,self.cat)
 def test_no_quality_refit_and_distinct_comparators(self):
  old=copy.deepcopy(self.policy);r=self.call();self.assertEqual(r['selected'],{'WSM':'b','B1':'b','B2':'a'})
  self.assertEqual(self.policy,old);self.assertEqual(r['candidates'][0]['quality_reference'],.7)
 def test_disabled_family_abstains_in_all_strategies_without_dropping_candidates(self):
  self.policy['diagnostic']['summary']['enabled_for_P3']=False;r=self.call()
  self.assertTrue(all(r['abstained'].values()));self.assertEqual(len(r['candidates']),2)
 def test_same_admissibility_and_unknown_never_zero(self):
  self.cat['models'][0]['quality']['summary']=None
  self.cat['models'][1]['eur_per_1k']=None;r=self.call()
  self.assertTrue(all(r['abstained'].values()));self.assertIsNone(r['candidates'][0]['utilities']['quality'])
 def test_clips_bound_exceedance_and_constant_metric(self):
  self.assertEqual(p.utility(2,{'min':0,'max':1},higher=True),(1.,'above'))
  self.assertEqual(p.utility(-1,{'min':0,'max':1},higher=False),(1.,'below'))
  self.assertEqual(p.utility(2,{'min':1,'max':1},higher=False),(1.,'above'))
 def test_quality_threshold_is_applied_before_utility(self):
  self.cat['models'][0]['quality']['summary']=.59;r=self.call()
  self.assertFalse(r['candidates'][0]['eligible']);self.assertTrue(all(v=='b' for v in r['selected'].values()))
 def test_remote_cannot_bypass_local_privacy(self):
  for m in self.cat['models']:m['location']='remote'
  self.assertTrue(all(self.call()['abstained'].values()))
