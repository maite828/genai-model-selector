import asyncio
import json
import unittest
from unittest.mock import patch
from evaluation.experiment import grading_normalize as g


class GradingNormalizationTests(unittest.TestCase):
    def row(self):return next(r for r in g.anchors.validation_cases() if r['id']=='A-K-omit')
    def v(self,row):return {'id':row['id'],'r':'ok','errors':[],
        'anchors':['correcto','correcto','ausente'],'checks':['incumple','cumple'],'cl':3,'why':{}}
    def parse(self,row,v):return g.parse_batch(json.dumps({'rows':[v]}),[row])[row['id']]

    def test_unusable_reference_has_null_axes_not_zero_or_fabricated_missing_anchors(self):
        row=self.row();v=self.v(row);v.update(r='conflict',anchors=[],checks=[],why={'ref':'Fuentes incompatibles'})
        out=self.parse(row,v)
        self.assertIsNone(out['Q_IA']);self.assertIsNone(out['scores'])
        self.assertEqual(out['source_verdict']['anchors'],[])
        v['r']='ok'
        with self.assertRaises(ValueError):self.parse(row,v)

    def test_evidence_derives_exact_anchor_and_check_without_changing_states(self):
        row=self.row();v=self.v(row);out=self.parse(row,v)
        self.assertEqual((out['scores']['c'],out['scores']['cov'],out['scores']['i']),(3,2,2))
        self.assertIn(row['packet']['reference']['expected_points'][2],out['derived_evidence']['cov'][0])
        self.assertEqual(out['source_verdict'],v)
        self.assertIsNotNone(out['Q_IA'])

    def test_normalization_never_invents_error_quotes_or_clarity_evidence(self):
        row=self.row();v=self.v(row);v['cl']=2
        self.assertIsNone(self.parse(row,v)['Q_IA'])
        v['cl']=3;v['errors']=[{'severity':'central','quote':'No existe en el texto','reference':'Contraste','critical':True}]
        self.assertIsNone(self.parse(row,v)['Q_IA'])

    def test_failed_reanalysis_gate_prevents_credentials_and_api(self):
        with patch.object(g.base,'load',return_value={}),patch.object(g,'validate',return_value={'passed':False}), \
             patch.object(g.base,'read_key') as key,patch.object(g.base,'execute_provider') as execute:
            with self.assertRaisesRegex(ValueError,'gate failed'):asyncio.run(g.run('unused'))
            key.assert_not_called();execute.assert_not_called()


if __name__=='__main__':unittest.main()
