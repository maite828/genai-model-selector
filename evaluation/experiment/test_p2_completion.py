import copy
import unittest
from evaluation.experiment import p2_completion as c
from catalogue import TASKS


class DiagnosticTests(unittest.TestCase):
 def setUp(self):
  self.p1={s:{t:{'rated':20,'Q_IA_mean':.6} for t in TASKS} for s in ('A','B')}
  self.cells={s:{t:{'rated':5,'Q_IA_mean':.6} for t in TASKS} for s in ('A','B')}
 def test_improvement_also_disables_entire_family(self):
  self.cells['A']['reasoning']['Q_IA_mean']=.8
  v=c.diagnostic(self.cells,self.p1)
  self.assertFalse(v['reasoning']['enabled_for_P3']);self.assertTrue(v['code']['enabled_for_P3'])
  self.assertEqual(self.p1['A']['reasoning']['Q_IA_mean'],.6)
 def test_missing_grade_or_profile_disables_family(self):
  self.cells['B']['summary']['rated']=4
  self.p1['A']['code']['Q_IA_mean']=None
  v=c.diagnostic(self.cells,self.p1)
  self.assertFalse(v['summary']['enabled_for_P3']);self.assertFalse(v['code']['enabled_for_P3'])
 def test_bounds_include_all_models_and_use_frozen_reference(self):
  cases=[{'task':t,'prompt':'x'*(i*4+1)} for t in TASKS for i in range(5)]
  cat={'models':[{'quality':{t:.2 for t in TASKS},'eur_per_1k':.1},{'quality':{t:.9 for t in TASKS},'eur_per_1k':.2}]}
  b=c.normalization(cases,cat)['code']
  self.assertEqual(b['quality'],{'min':.2,'max':.9,'n':10})
  self.assertAlmostEqual(b['cost']['min'],.1*513/1000);self.assertAlmostEqual(b['cost']['max'],.2*517/1000)
