import json
import unittest
from evaluation.experiment import quote_evidence as m


class QuoteEvidenceTests(unittest.TestCase):
    def test_only_paired_bold_delimiters_are_removed_with_exact_offsets(self):
        response='* **Evaluación**: Evaluada (sí)'
        span=m.literal_span(response,'Evaluación: Evaluada (sí)')
        self.assertEqual(response[span['start']:span['end']],span['literal_quote'])
        self.assertEqual(span['literal_quote'],'Evaluación**: Evaluada (sí)')

    def test_fabricated_values_whitespace_and_unpaired_markup_stay_unknown(self):
        for response,quote in [('**Hora**: 17','Hora: 22'),('**Hora**: 17','Hora:  17'),('**Hora: 17','Hora: 17')]:
            self.assertIsNone(m.literal_span(response,quote))

    def test_ambiguous_occurrences_stay_unknown(self):
        self.assertIsNone(m.literal_span('**Hora**: 17 y **Hora**: 17','Hora: 17'))

    def test_literal_quotes_are_never_rewritten(self):
        self.assertIsNone(m.literal_span('**Hora**: 17','17'))

    def test_code_delimiters_do_not_establish_bold_formatting(self):
        for response in ['`**Hora**: 17`','```text\n**Hora**: 17\n```']:
            self.assertIsNone(m.literal_span(response,'Hora: 17'))

    def test_recovery_keeps_raw_verdict_and_all_dimensions(self):
        row={'id':'X','packet':{'response':'**Hora**: 17','reference':{'expected_points':['a','b','c'],'format_checks':['x','y']},'preprocessing':{'known_format_checks':{}}}}
        raw={'id':'X','r':'ok','errors':[{'severity':'central','quote':'Hora: 17','reference':'Hora: 3','critical':True}],'anchors':['incorrecto','correcto','correcto'],'checks':['cumple','cumple'],'cl':3,'why':{}}
        text=json.dumps({'rows':[raw]});strict=m.parent.parse(text,row)['X'];derived=m.assess(text,row)
        self.assertIsNone(strict['Q_IA']);self.assertIsNotNone(derived['Q_IA'])
        self.assertEqual(strict['scores'],derived['scores']);self.assertEqual(derived['source_verdict'],raw)
        self.assertEqual(derived['strict_eligibility_issues'],['error_quote_not_in_response'])

    def test_auxiliary_notes_are_retained_without_becoming_scoring_fields(self):
        row={'id':'X','packet':{'response':'Respuesta','reference':{'expected_points':['a','b','c'],'format_checks':['x','y']},'preprocessing':{'known_format_checks':{}}}}
        raw={'id':'X','r':'ok','errors':[],'anchors':['correcto']*3,'checks':['cumple']*2,'cl':3,'why':{'fmt':'Comentario auxiliar'}}
        a=m.assess(json.dumps({'rows':[raw]}),row)
        self.assertEqual(a['Q_IA'],1);self.assertEqual(a['source_verdict'],raw)
        self.assertEqual(a['auxiliary_notes_preserved_separately'],{'fmt':'Comentario auxiliar'})
        self.assertNotIn('fmt',a['verdict']['why'])
        raw['cl']=4
        self.assertIsNone(m.assess(json.dumps({'rows':[raw]}),row)['Q_IA'])

    def test_extra_notes_cannot_replace_missing_clarity_evidence(self):
        row={'id':'X','packet':{'response':'Respuesta','reference':{'expected_points':['a','b','c'],'format_checks':['x','y']},'preprocessing':{'known_format_checks':{}}}}
        raw={'id':'X','r':'ok','errors':[],'anchors':['correcto']*3,'checks':['cumple']*2,'cl':2,'why':{'fmt':'No explica claridad'}}
        a=m.assess(json.dumps({'rows':[raw]}),row)
        self.assertIsNone(a['Q_IA']);self.assertIn('missing_clarity_evidence',a['eligibility_issues'])


if __name__=='__main__':unittest.main()
