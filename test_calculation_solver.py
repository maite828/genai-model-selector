import json
import unittest
from calculation_solver import build_payload,resolve
from verification import OutputContract,VerificationError


class CalculatorPlanChecks(unittest.TestCase):
    def test_answer_is_built_from_exact_calculator_not_model_numeric_claims(self):
        c=OutputContract(fields={'price':'number','discount':'number'})
        r=resolve('{"calculos":{"price":"200*(1-15/100)*(1-20/100)",'
                  '"discount":"100*(1-(1-15/100)*(1-20/100))"},"datos":{}}',c)
        self.assertEqual(r['answer'],{'price':136,'discount':32})
        self.assertFalse(r['semantic_validity_verified'])
        self.assertFalse(r['model_can_override_numeric_results'])

    def test_inconsistent_fields_cannot_override_receipts(self):
        c=OutputContract(fields={'n':'integer'})
        for t in ['{"calculos":{"n":"2+3"},"datos":{"n":999}}',
                  '{"calculos":{"n":"3/2"},"datos":{}}',
                  '{"calculos":{"n":"__import__(\"os\")"},"datos":{}}',
                  '{"calculos":{"n":"1/0"},"datos":{}}']:
            with self.assertRaises(VerificationError):resolve(t,c)

    def test_correct_calculation_does_not_prove_correct_problem_translation(self):
        r=resolve('{"calculos":{"n":"2+2"},"datos":{}}',OutputContract(fields={'n':'number'}))
        self.assertEqual(r['answer']['n'],4)
        self.assertFalse(r['semantic_validity_verified'])

    def test_only_structural_contract_and_prompt_are_sent(self):
        p=build_payload('fixture','Quantity stated here.',OutputContract(fields={'n':'integer'}),{'seed':42})
        self.assertNotIn('expected',p['prompt'])
        self.assertEqual(p['format']['properties']['calculos']['properties']['n']['type'],'string')


if __name__=='__main__':unittest.main()
