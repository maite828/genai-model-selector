import copy,unittest
from pydantic import ValidationError
from evaluation.experiment.judge import controls,evaluate_plan,Verdict

class JudgeControlTests(unittest.TestCase):
    def rows(self):
        return [{**r,'verdict':{'c':3 if r['expected_good'] else 0,'critical_error':not r['expected_good'],'uncertain':False}} for r in controls()]
    def test_perfect_synthetic_control_passes_without_human_agreement_claim(self):
        r=evaluate_plan(self.rows());self.assertTrue(r['passed']);self.assertIn('not human agreement',r['scope'])
    def test_all_good_bias_missing_schema_and_incomplete_control_fail(self):
        rows=self.rows()
        for r in rows:r['verdict'].update(c=3,critical_error=False)
        self.assertFalse(evaluate_plan(rows)['passed'])
        rows=self.rows();rows[0]['verdict']=None;self.assertFalse(evaluate_plan(rows)['passed'])
        self.assertFalse(evaluate_plan(self.rows()[:-1])['passed'])
    def test_two_style_class_flips_fail_predeclared_threshold(self):
        rows=self.rows()
        for r in rows[-6:-4]:r['verdict']['c']=0 if r['expected_good'] else 3;r['verdict']['critical_error']=r['expected_good']
        self.assertFalse(evaluate_plan(rows)['passed'])
    def test_schema_rejects_invented_precision_or_strings_for_scores(self):
        base={'c':3,'cov':3,'i':3,'cl':3,'critical_error':False,'uncertain':False,'reason':'Fiel a los hechos de referencia.'}
        self.assertEqual(Verdict.model_validate(base).c,3)
        for value in ('3',3.5,4):
            bad=dict(base,c=value)
            with self.assertRaises(ValidationError):Verdict.model_validate(bad)

if __name__=='__main__':unittest.main()
