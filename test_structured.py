import unittest
from structured import build_payload, parse_answer
from verification import OutputContract, VerificationError


class StructuredPolicies(unittest.TestCase):
    def setUp(self):
        self.contract = OutputContract(fields={'dia':'string', 'hora':'string'})

    def test_schema_types_do_not_encode_solution_values(self):
        payload = build_payload('fixture', 'Día y hora a partir del enunciado.',
            self.contract, 'self_check', options={'seed':42})
        schema = payload['format']['properties']['respuesta']
        self.assertEqual(schema['properties']['dia']['type'], 'string')
        self.assertNotIn('martes', str(payload))
        with self.assertRaises(ValueError):
            build_payload('fixture', 'exercise', OutputContract(fields={'x':'string'},
                enums={'x':['gold']}), 'typed', options={})

    def test_self_check_is_not_an_independent_verified_answer(self):
        result = parse_answer('{"comprobacion":"Sumar horas y cambiar de día.",'
                              '"respuesta":{"dia":"martes","hora":"03:30"}}',
                              self.contract, 'self_check')
        self.assertFalse(result['independently_verified'])
        self.assertEqual(result['answer']['hora'], '03:30')

    def test_invalid_or_duplicated_fields_and_wrong_types_fail_closed(self):
        for text in ['{"dia":5,"hora":22}', '{"dia":"a","dia":"b","hora":"x"}',
                     '{"dia":"a","hora":"x","extra":0}']:
            with self.assertRaises(VerificationError):parse_answer(text,self.contract,'typed')
        for text in ['{"respuesta":{"dia":"a","hora":"x"}}',
                     '{"comprobacion":"","respuesta":{"dia":"a","hora":"x"}}']:
            with self.assertRaises(VerificationError):parse_answer(text,self.contract,'self_check')

    def test_policy_does_not_mutate_shared_options_or_claim_a_proof(self):
        options={'temperature':0,'num_predict':512}
        p=build_payload('fixture','exercise',self.contract,'typed',options=options)
        p['options']['num_predict']=1
        self.assertEqual(options['num_predict'],512)
        self.assertFalse(parse_answer('{"dia":"a","hora":"b"}',self.contract,'typed')['independently_verified'])


if __name__=='__main__':unittest.main()
