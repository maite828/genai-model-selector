import copy
import unittest
from evaluation.experiment.diagnose import make_payload, decision


class DiagnosisChecks(unittest.TestCase):
    def test_gold_is_not_used_by_generation_payload(self):
        case={'prompt':'Compute from the provided facts.','fields':{'x':'number'},'expected':{'x':42}}
        g={'keep_alive':'5m','options':{'seed':42,'num_predict':512}}
        for policy in ('raw','typed','self_check'):
            first=make_payload(case,policy,'fixture',g)
            changed=copy.deepcopy(case);changed['expected']={'x':'SECRET_GOLD_NOT_FOR_GENERATION'}
            self.assertEqual(first,make_payload(changed,policy,'fixture',g))
            self.assertNotIn('SECRET_GOLD',str(first))

    def test_fixed_rule_can_reject_both_candidates_and_prefers_simpler_on_tie(self):
        self.assertIsNone(decision({'raw':0,'typed':8,'self_check':8}))
        self.assertEqual(decision({'raw':0,'typed':10,'self_check':10}),'typed')
        self.assertEqual(decision({'raw':0,'typed':8,'self_check':10}),'self_check')


if __name__=='__main__':unittest.main()
