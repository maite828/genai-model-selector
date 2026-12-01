import copy
import unittest
from evaluation.experiment.reasoning_quality import assess


class ReasoningQualityTests(unittest.TestCase):
    def material(self):
        return ({'assignment_id':'synthetic','response_sha256':'test-only','response':'{"x":9}',
            'case':{'expected_json':{'x':12}}},
            {'assignment_id':'synthetic','response_sha256':'test-only','uncertain':False,'c':0,'cl':3,
                'critical_error':True,'quote':'9','reason':'9 differs from the requested central result 12.','clarity_reason':'Clear single JSON value.'})

    def test_wrong_value_keeps_structural_coverage_and_instruction_score_separate(self):
        p,a=self.material();out=assess(p,a)
        self.assertEqual(out['verdict'],dict(c=0,cov=3,i=3,cl=3,critical_error=True))
        self.assertEqual(out['Q_IA'],.5)

    def test_wrong_type_fails_delivery_without_inventing_hidden_steps(self):
        p,a=self.material();p['response']='{"x":[9]}';out=assess(p,a)
        self.assertEqual(out['verdict']['cov'],0);self.assertEqual(out['verdict']['i'],2)

    def test_ambiguity_suppresses_scores_and_does_not_invent_zero(self):
        p,a=self.material();a.update(uncertain=True,reason='Unresolved representation.')
        out=assess(p,a);self.assertIsNone(out['Q_IA']);self.assertIsNone(out['verdict'])

    def test_original_quote_identity_and_reduced_axis_evidence_required(self):
        p,a=self.material()
        for update in [{'quote':'never present'},{'response_sha256':'other'},{'c':True},{'cl':1,'clarity_reason':''}]:
            bad=copy.deepcopy(a);bad.update(update)
            with self.assertRaises(ValueError):assess(p,bad)


if __name__=='__main__':unittest.main()
