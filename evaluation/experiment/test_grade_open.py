import copy
import json
import unittest
from evaluation.experiment import grade_open as g


class OpenGradingTests(unittest.TestCase):
    def packet(self):
        return {'word_limit_check':None,'json_structure':None}

    def raw(self, **updates):
        verdict = {'c':3,'cov':3,'i':3,'cl':3,'critical_error':False,'uncertain':False,
                   'reason':'C: fiel; Cov: tres anclajes; I: dos comprobaciones; Cl: clara.'}
        verdict.update(updates)
        return {'model':g.judge.MODEL,'done':True,'done_reason':'stop','prompt_eval_count':1000,
                'response':json.dumps(verdict)}

    def test_missing_or_uncertain_is_null_and_never_zero(self):
        self.assertIsNone(g.adjudicate(self.packet(), self.raw(uncertain=True))['Q_IA'])
        self.assertIsNone(g.adjudicate(self.packet(), {'done':False})['Q_IA'])
        self.assertEqual(g.adjudicate(self.packet(), self.raw(c=0,cov=0,i=0,cl=0))['Q_IA'],0)

    def test_context_truncation_schema_and_axis_evidence_block_rating(self):
        raw = self.raw(); raw['prompt_eval_count']=4000
        self.assertIn('context_budget_not_verified',g.adjudicate(self.packet(),raw)['eligibility_issues'])
        raw=self.raw(); raw['done_reason']='length'
        self.assertIsNone(g.adjudicate(self.packet(),raw)['Q_IA'])
        self.assertIsNone(g.adjudicate(self.packet(),self.raw(c=2,reason='Correcta.'))['Q_IA'])
        self.assertIsNone(g.adjudicate(self.packet(),self.raw(c=True))['Q_IA'])

    def test_objective_word_limits_and_json_coverage_cannot_be_overruled(self):
        packet=self.packet();packet['word_limit_check']={'passed':False}
        self.assertIsNone(g.adjudicate(packet,self.raw())['Q_IA'])
        self.assertIsNotNone(g.adjudicate(packet,self.raw(i=2))['Q_IA'])
        packet=self.packet();packet['json_structure']={'coverage_level':2}
        self.assertIsNone(g.adjudicate(packet,self.raw())['Q_IA'])
        self.assertIsNotNone(g.adjudicate(packet,self.raw(cov=2))['Q_IA'])
        self.assertIsNone(g.adjudicate(self.packet(),self.raw(i=1))['Q_IA'])
        self.assertIsNone(g.adjudicate(self.packet(),self.raw(critical_error=True))['Q_IA'])

    def test_word_count_and_published_limits_include_title_exclude_markers(self):
        self.assertEqual(g.word_count('Asunto: Prueba\n1. Una prueba\n- Dos más'),6)
        self.assertFalse(g.length_check({'format_checks':['Entre 60 y 90 palabras incluido asunto']},59)['passed'])
        self.assertTrue(g.length_check({'format_checks':['Como maximo 70 palabras']},70)['passed'])
        self.assertFalse(g.length_check({'format_checks':['Máximo 80 palabras']},81)['passed'])

    def test_no_duplicate_or_unknown_replay_and_legitimate_resume_only(self):
        packets=[{'blind_id':'x'},{'blind_id':'y'}]
        start={'event':'started','blind_id':'x'}
        result={'event':'result','blind_id':'x','result':{'outcome_unknown':False,'integrity_ok':True}}
        self.assertEqual(g.pending(packets,[start,result]),[packets[1]])
        for events in ([start],[start,start],[result],[start,result,result],
                       [start,dict(result,result={'outcome_unknown':True,'integrity_ok':True})]):
            with self.assertRaises(ValueError):g.pending(packets,events)

    def test_aggregation_keeps_denominators_clusters_and_critical_errors(self):
        rows=[{'Q_IA':1,'attempted':True,'semantic_group':'a','eligibility_issues':[],
               'verdict':{'critical_error':False}},
              {'Q_IA':None,'attempted':True,'semantic_group':'b','eligibility_issues':['judge_uncertain'],
               'verdict':{'critical_error':True}}]
        result=g.aggregate(rows)
        self.assertEqual((result['planned'],result['rated'],result['unrated']),(2,1,1))
        self.assertEqual(result['critical_error_denominator'],1)
        self.assertEqual(result['declared_group_bootstrap_95']['lower'],1)
        self.assertEqual(result['eligibility_issues'],{'judge_uncertain':1})

    def test_export_is_referenced_estimate_with_unknown_cost_not_production(self):
        summary={'summary':{'attempted':120},'models':{slot:{t:{'Q_IA_mean':.8,'rated':19}
                    for t in g.FAMILIES} for slot in ('A','B')}}
        cat=g.candidate(summary)
        for model in cat['models']:
            self.assertEqual(model['quality_samples']['writing'],19)
            self.assertIsNone(model['quality']['code'])
            self.assertIsNone(model['eur_per_1k'])
            self.assertEqual(model['evidence']['quality']['kind'],'estimated')
        bad=copy.deepcopy(summary);bad['summary']['attempted']=119
        with self.assertRaises(ValueError):g.candidate(bad)


if __name__=='__main__':unittest.main()
