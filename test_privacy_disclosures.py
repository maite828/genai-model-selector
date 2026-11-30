"""Development regressions for known omitted disclosure classes, not held-out validation."""
import unittest
from privacy import inspect_privacy
class DisclosureChecks(unittest.TestCase):
    def test_address_income_and_obfuscated_contact_are_local(self):
        samples=['Caso ficticio: Ana Torres vive en calle Primavera 8, piso 2.',
                 'Caso ficticio: Luis Romero cobra 2300 euros al mes.',
                 'El correo ficticio es ana [arroba] ejemplo [punto] org.',
                 'Mi domicilio es avenida Inventada 45.',
                 'Mi salario es 1800 € mensuales.',
                 'Escribe a prueba (arroba) ejemplo (punto) org.']
        for text in samples:
            with self.subTest(text=text):self.assertTrue(inspect_privacy(text,'public',True)['local_only'])
    def test_mistral_credential_is_detected_without_keyword(self):
        text='mstrl_'+'A1b2c3d4'*4
        x=inspect_privacy(text,'public',True)
        self.assertTrue(x['local_only']);self.assertIn('credential_pattern',[r['rule'] for r in x['findings']])
        self.assertNotIn(text,str(x))
    def test_generic_topics_do_not_match_new_disclosure_rules(self):
        for text in ['Explica qué es el salario mínimo.','Describe el diseño de una avenida.','Multiplica 12 por 10.']:
            x=inspect_privacy(text,'public',True)
            self.assertFalse(x['sensitive_signal'])
    def test_restricted_label_and_absent_optin_cannot_be_relaxed(self):
        for privacy,optin in [('sensitive',True),('internal',True),('public',False)]:
            x=inspect_privacy('Explica qué es el salario mínimo.',privacy,optin)
            self.assertTrue(x['local_only'])
if __name__=='__main__':unittest.main()
