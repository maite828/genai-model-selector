import unittest
from evaluation.experiment.rubric import json_coverage

class JsonCoverageTests(unittest.TestCase):
    def test_one_correct_final_value_can_achieve_full_coverage(self):
        r=json_coverage('{"resultado":42}',{'resultado':42})
        self.assertEqual(r['coverage_level'],3)
        self.assertEqual(r['required_count'],1)

    def test_wrong_value_is_complete_but_not_declared_correct(self):
        r=json_coverage('{"resultado":-99}',{'resultado':42})
        self.assertEqual(r['coverage_level'],3)
        self.assertNotIn('correct',r);self.assertNotIn('human_Q',r)

    def test_missing_fields_and_wrong_types_have_predeclared_levels(self):
        ref={'a':1,'b':2,'c':3,'d':4}
        for text,expected in [('{}',0),('{"a":1}',1),('{"a":1,"b":2}',2),('{"a":true,"b":null}',0),('{"a":1,"b":2,"c":3,"d":4}',3)]:
            self.assertEqual(json_coverage(text,ref)['coverage_level'],expected)

    def test_duplicates_nonfinite_and_extra_keys_are_not_hidden_reasoning(self):
        for text in ('{"a":1,"a":2}','{"a":1e999}','{"a":NaN}','[]','```json\n{"a":1}\n```'):
            self.assertEqual(json_coverage(text,{'a':1})['coverage_level'],0)
        # Extra fields affect instruction compliance, not completeness of required fields.
        self.assertEqual(json_coverage('{"a":1,"extra":2}',{'a':1})['coverage_level'],3)

if __name__=='__main__':unittest.main()
