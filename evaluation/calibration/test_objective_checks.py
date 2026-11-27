import unittest
from objective_checks import check_json


class ObjectiveTests(unittest.TestCase):
    def test_equivalent_numbers_order_and_accents(self):
        self.assertTrue(check_json('{"b":6.8000000001,"a":"Catálogo"}',{'a':'catalogo','b':6.8})['reference_match'])

    def test_invalid_objects_duplicates_nonfinite_and_markdown(self):
        for text in ('{"x":1,"x":2}','{"x":NaN}','{"x":1e999}','```json\n{}\n```','[]'):
            self.assertFalse(check_json(text,{})['json_object_valid'])

    def test_extra_keys_wrong_list_order_and_boolean_are_not_equivalent(self):
        for text,expected in (('{"x":1,"y":2}',{'x':1}),('{"x":true}',{'x':1}),('{"x":[2,1]}',{'x':[1,2]})):
            self.assertFalse(check_json(text,expected)['reference_match'])


if __name__=='__main__':unittest.main()
