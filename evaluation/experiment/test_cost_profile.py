import copy
import unittest
from evaluation.experiment import cost_profile as m
from catalogue import TASKS

class CostProfileTests(unittest.TestCase):
    def fixtures(self):
        q={'rated':200,'all_cells_twenty_rated':True,'candidate':{'version':'fixture','mode':'empirical','active_criteria':['quality','cost'],'models':[
            {'id':ident,'name':ident,'location':'local','quality':{t:.7 for t in TASKS},'quality_samples':{t:20 for t in TASKS},'eur_per_1k':None,'g_per_1k':None,
             'evidence':{'quality':{'kind':'estimated','reference':'fixture-quality'},'cost':{'kind':'unknown'},'emissions':{'kind':'unknown'}}} for ident in ('local-small','local-large')]}}
        c={'version':m.cost_scenarios.VERSION,'record_count':200,'scenarios':[{'central':True,'lifetime_active_hours':6000,'assumed_AC_watts':20,'models':{s:{'n':100,'in_sample_envelope_eur_per_1k_planning_tokens':v} for s,v in [('A',.002),('B',.009)]}}]}
        return q,c
    def test_proposal_populates_estimated_cost_only_without_mutating_sources(self):
        q,c=self.fixtures();before=copy.deepcopy(q);cat,rates=m.propose(q,c)
        self.assertEqual(q,before);self.assertEqual(cat.models[0].eur_per_1k,.002)
        self.assertEqual(cat.models[0].evidence['cost'].kind,'estimated');self.assertIsNone(cat.models[0].g_per_1k)
        self.assertNotIn('emissions',cat.active_criteria)
    def test_partial_quality_or_changed_assumptions_cannot_produce_a_proposal(self):
        for field in ('quality','power','count'):
            q,c=self.fixtures()
            if field=='quality':q['rated']=199
            elif field=='power':c['scenarios'][0]['assumed_AC_watts']=40
            else:c['scenarios'][0]['models']['A']['n']=99
            with self.assertRaises(ValueError):m.propose(q,c)
