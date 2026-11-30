import json
import unittest
from evaluation.experiment import grade_records as g


class RecordIsolationTests(unittest.TestCase):
    def rows(self):return g.anchors.validation_cases()[:2]
    def rating(self,row):return {'id':row['id'],'r':'ok','errors':[],
        'anchors':['correcto']*3,'checks':['cumple']*2,'cl':3,'why':{}}

    def test_long_actual_quote_is_preserved_and_full_attribution_checked(self):
        row=self.rows()[0];quote=row['packet']['response'];self.assertGreater(len(quote),60)
        # Extend the fixture text, not a real captured response, beyond the former bound.
        row['packet']['response']=quote+' '+quote;full=row['packet']['response']
        v=self.rating(row);v['errors']=[{'severity':'central','quote':full,'reference':'Synthetic contrast','critical':True}]
        out=g.parse_batch(json.dumps({'rows':[v]}),[row])[row['id']]
        self.assertEqual(out['derived_evidence']['errors'][0]['quote'],full)
        self.assertIsNotNone(out['Q_IA'])
        v['errors'][0]['quote']=full+' invented tail'
        self.assertIsNone(g.parse_batch(json.dumps({'rows':[v]}),[row])[row['id']]['Q_IA'])

    def test_one_invalid_record_does_not_erase_other_known_ids(self):
        rows=self.rows();ratings=[self.rating(r) for r in rows];ratings[1]['cl']='3'
        out=g.parse_batch(json.dumps({'rows':ratings}),rows)
        self.assertIsNotNone(out[rows[0]['id']]['Q_IA'])
        self.assertIsNone(out[rows[1]['id']]['Q_IA'])
        with self.assertRaises(ValueError):g.parse_batch(json.dumps({'rows':ratings[:1]}),rows)

    def test_reference_unknown_is_not_zero_and_missing_evidence_is_not_repaired(self):
        row=self.rows()[0];v=self.rating(row);v.update(r='missing',anchors=[],checks=[])
        out=g.parse_batch(json.dumps({'rows':[v]}),[row])[row['id']]
        self.assertIsNone(out['scores']);self.assertIsNone(out['Q_IA'])
        v.update(r='ok',anchors=['correcto']*3,checks=['cumple']*2,cl=2)
        self.assertIsNone(g.parse_batch(json.dumps({'rows':[v]}),[row])[row['id']]['Q_IA'])

    def test_missing_material_reference_is_unknown_even_if_model_incorrectly_calls_it_usable(self):
        row=self.rows()[0];row['packet']['reference']['expected_points']=[];v=self.rating(row)
        out=g.parse_batch(json.dumps({'rows':[v]}),[row])[row['id']]
        self.assertIsNone(out['Q_IA']);self.assertIsNone(out['scores'])
        self.assertEqual(out['verdict']['reference_state_source'],'deterministic_material_validation')


if __name__=='__main__':unittest.main()
