import unittest
from evaluation.experiment.p3_analysis import selected_rows,strategy_summary,paired
class PairedP3Tests(unittest.TestCase):
 def test_unknown_success_is_not_zero_effective_quality(self):
  rows=[{'WSM':{'abstained':False,'Q_IA':None,'critical_error':None,'effective_quality':None,'estimated_cost_eur':1}},
        {'WSM':{'abstained':True,'Q_IA':None,'critical_error':None,'effective_quality':0.,'estimated_cost_eur':0.}}]
  v=strategy_summary(rows,'WSM');self.assertIsNone(v['effective_quality_mean']);self.assertEqual(v['effective_quality_range_due_to_missing'],[0.,.5]);self.assertEqual(v['quality_rated'],0)
 def test_quality_pairs_exclude_unknown_but_keep_denominator(self):
  rows=[{'semantic_group':'a','WSM':{'Q_IA':.8},'B2':{'Q_IA':.6}}, {'semantic_group':'b','WSM':{'Q_IA':1.},'B2':{'Q_IA':None}}]
  v=paired(rows,'WSM','B2','Q_IA');self.assertEqual(v['paired_n'],1);self.assertEqual(v['missing_pairs'],1);self.assertAlmostEqual(v['mean_difference'],.2)
 def test_identical_reused_response_has_zero_difference(self):
  rows=[{'semantic_group':str(i),'WSM':{'Q_IA':v},'B1':{'Q_IA':v}} for i,v in enumerate([.2,.9,1.])]
  v=paired(rows,'WSM','B1','Q_IA');self.assertEqual(v['mean_difference'],0);self.assertEqual((v['bootstrap_95']['lower'],v['bootstrap_95']['upper']),(0,0))
 def test_ineligible_choice_cannot_be_analysed_as_success(self):
  grades=[{'case_id':'a','generator_slot':s,'task':'code','semantic_group':'g','Q_IA':1,'verdict':{'critical_error':False}} for s in ('A','B')]
  decisions=[{'case_id':'a','decision':{'selected':{'WSM':'local-small'},'candidates':[{'id':'local-small','eligible':False}]}}]
  with self.assertRaises(ValueError):selected_rows(decisions,grades)
