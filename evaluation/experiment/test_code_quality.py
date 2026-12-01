import copy
import unittest
from evaluation.experiment.code_quality import assess, objective_format


class CodeQualityTests(unittest.TestCase):
    def material(self):
        p={'assignment_id':'synthetic','response_sha256':'test-only',
            'response':'```python\ndef f(x):\n    return x + 1\n```',
            'case':{'format_checks':['Solo la funcion solicitada, sin bloque Markdown','Sin imports, ejemplos ni explicaciones'],
                'code_tests':{'function':'f'},'expected_points':['Calcula','Frontera','Firma']},
            'fixture_result':{'executed':True,'cleanup_confirmed':True,'fixtures_passed':6,'original_fixture_count':6}}
        a={'assignment_id':'synthetic','response_sha256':'test-only','anchors':[True,True,True],
            'anchor_evidence':['Inspected algorithm','Inspected boundary','Inspected signature'],'cl':3,'clarity_evidence':'Clear function'}
        c={'assessment':'no_additional_issue_identified','critical_error_assessment':False,'evidence':'Synthetic fixture evidence'}
        return p,a,c

    def test_functional_correctness_requires_isolated_fixtures_and_contract(self):
        p,a,c=self.material();self.assertEqual(assess(p,a,c)['verdict']['c'],3)
        p['fixture_result']['fixtures_passed']=5
        self.assertEqual(assess(p,a,c)['verdict']['c'],2)
        p['fixture_result']['fixtures_passed']=2
        self.assertEqual(assess(p,a,c)['verdict']['c'],1)
        p['fixture_result']['fixtures_passed']=0
        self.assertEqual(assess(p,a,c)['verdict']['c'],0)
        p['fixture_result']['executed']=False
        with self.assertRaises(ValueError):assess(p,a,c)

    def test_contract_violation_caps_code_correctness_despite_fixture_pass(self):
        p,a,c=self.material();c['assessment']='violated'
        self.assertEqual(assess(p,a,c)['verdict']['c'],2)

    def test_uncertainty_remains_null_not_zero_or_success(self):
        p,a,c=self.material();c['assessment']='uncertain';r=assess(p,a,c)
        self.assertIsNone(r['Q_IA']);self.assertIsNone(r['verdict'])

    def test_published_overlapping_markdown_requirements_remain_separate(self):
        p,_,_=self.material();self.assertEqual(objective_format(p),[False,True])
        p['case']['format_checks'][1]='Sin imports, Markdown, ejemplos ni explicaciones'
        self.assertEqual(objective_format(p),[False,False])
        p['response']='def f(x):\n    return x + 1'
        self.assertEqual(objective_format(p),[True,True])

    def test_missing_inspection_evidence_or_changed_identity_cannot_score(self):
        p,a,c=self.material()
        for update in [{'response_sha256':'changed'},{'anchors':[True]},{'cl':True},{'anchor_evidence':['','','']}]:
            bad=copy.deepcopy(a);bad.update(update)
            with self.assertRaises(ValueError):assess(p,bad,c)


if __name__=='__main__':unittest.main()
