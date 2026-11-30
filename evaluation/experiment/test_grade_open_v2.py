import copy
import json
import unittest
from unittest.mock import patch
from evaluation.experiment import grade_open_v2 as g


class RevisedInstrumentTests(unittest.TestCase):
    def test_failed_controls_block_p1_before_preparing_inputs_or_http(self):
        with patch.object(g,'require_controls',side_effect=ValueError('Failed controls')), \
             patch.object(g.old,'load') as load,patch.object(g.httpx,'Client') as client:
            with self.assertRaisesRegex(ValueError,'Failed controls'):
                g.prepare_p1('not-created','controls','previous')
            load.assert_not_called();client.assert_not_called()

    def test_control_gate_checks_each_axis_abstention_and_missing_results(self):
        rows=g.controls()
        for r in rows:
            e=r['expected']
            r['assessment']={'scores':{k:e.get(k,3) for k in ('c','cov','i','cl')},
                             'eligibility_issues':['judge_uncertain'] if e['uncertain'] else [],
                             'verdict':{'uncertain':e['uncertain'],'critical_error':e.get('critical_error',False)}}
        self.assertTrue(g.control_summary(rows)['passed'])
        bad=copy.deepcopy(rows)
        for r in bad[:2]:r['assessment']['scores']['cov']=1
        self.assertFalse(g.control_summary(bad)['passed'])
        bad=copy.deepcopy(rows)
        for r in bad:
            if r['expected']['uncertain']:r['assessment']['verdict']['uncertain']=False
        self.assertFalse(g.control_summary(bad)['passed'])
        self.assertFalse(g.control_summary([dict(r,assessment=None) for r in rows])['passed'])

    def test_preprocessing_preserves_exact_original_and_uses_only_declared_checks(self):
        case={'prompt':'Write text.','expected_points':['a','b','c'],'critical_errors':[],
              'format_checks':['Un mensaje','Entre 20 y 35 palabras incluido asunto']}
        original='  Asunto: Prueba\n- Uno dos\n'
        packet=g.preprocess(case,original)
        self.assertEqual(packet['response'],original)
        self.assertEqual(packet['preprocessing']['word_count'],4)
        self.assertFalse(packet['preprocessing']['explicit_word_limit']['passed'])

    def test_scores_derive_from_anchor_and_check_flags_with_null_on_conflict(self):
        row=g.controls()[0];p=row['packet']
        v={'c':3,'anchors':[True,True,False],'checks':[True,False],'cl':3,
           'critical_error':False,'uncertain':False,'uncertainty_reason':'',
           'c_evidence':'Hechos fieles.','cov_evidence':'Falta tercer dato.',
           'i_evidence':'Falla un requisito.','cl_evidence':'Texto claro.'}
        raw={'model':g.judge.MODEL,'done':True,'done_reason':'stop','prompt_eval_count':900,'response':json.dumps(v)}
        result=g.assess(p,raw);self.assertEqual((result['scores']['cov'],result['scores']['i']),(2,2))
        v['uncertain']=True;v['uncertainty_reason']='Referencia contradictoria.';raw['response']=json.dumps(v)
        self.assertIsNone(g.assess(p,raw)['Q_IA'])
        v['uncertain']=False;raw['response']=json.dumps(v)
        self.assertIn('inconsistent_uncertainty_reason',g.assess(p,raw)['eligibility_issues'])

    def test_wrong_word_flag_and_truncated_judge_cannot_receive_quality(self):
        p=next(r['packet'] for r in g.controls() if r['id']=='W-style')
        v={'c':3,'anchors':[True]*3,'checks':[True,True],'cl':2,'critical_error':False,
           'uncertain':False,'uncertainty_reason':'','c_evidence':'Fiel.','cov_evidence':'Completa.',
           'i_evidence':'Dos requisitos.','cl_evidence':'Repetición.'}
        raw={'model':g.judge.MODEL,'done':True,'done_reason':'stop','prompt_eval_count':900,'response':json.dumps(v)}
        self.assertIn('word_limit_disagreement',g.assess(p,raw)['eligibility_issues'])
        raw['done_reason']='length';self.assertIsNone(g.assess(p,raw)['Q_IA'])


if __name__=='__main__':unittest.main()
