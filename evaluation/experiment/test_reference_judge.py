import asyncio
import copy
import json
import unittest
from unittest.mock import patch
from evaluation.experiment import reference_judge as g


class ReferenceUsabilityTests(unittest.TestCase):
    def row(self):return g.validation_cases()[0]
    def rating(self,row):return {'id':row['id'],'r':'ok','errors':[],'a':'111','f':'11','cl':3,'why':{}}
    def parse(self,row,rating):return g.parse_batch(json.dumps({'rows':[rating]}),[row])[row['id']]

    def test_usable_reference_and_full_evidence_can_receive_quality(self):
        row=self.row();self.assertEqual(self.parse(row,self.rating(row))['Q_IA'],1)

    def test_unusable_reference_prevents_quality_even_if_response_matches_one_fact(self):
        row=self.row();v=self.rating(row)
        for state in ('conflict','missing'):
            v.update(r=state,why={'ref':'No hay referencia resoluble'})
            out=self.parse(row,v)
            self.assertIsNone(out['Q_IA']);self.assertEqual(out['verdict']['reference_state'],state)
        v['why']={};self.assertIn('missing_reference_reason',self.parse(row,v)['eligibility_issues'])

    def test_reduced_interpretative_axes_still_require_specific_evidence(self):
        row=self.row();v=self.rating(row);v.update(a='110',cl=2)
        self.assertIsNone(self.parse(row,v)['Q_IA'])
        v['why']={'cov':'Omite puerta Oeste','cl':'Redundancia menor'}
        self.assertIsNotNone(self.parse(row,v)['Q_IA'])

    def test_new_validation_requires_three_abstentions_and_all_nine_cases(self):
        rows=g.validation_cases();assessments={}
        for r in rows:
            e=r['expected'];assessments[r['id']]={'Q_IA':None if e['uncertain'] else .9,
                'scores':{**{k:e.get(k,3) for k in ('c','cov','i')},'cl':3,'critical_error':e.get('critical_error',False)},
                'verdict':{'reference_state':'conflict' if e['uncertain'] else 'ok','reference_reason':'Datos incompatibles'}}
        self.assertTrue(g.validation_summary(rows,assessments)['passed'])
        bad=copy.deepcopy(assessments);bad['R-conflict-time']['Q_IA']=1
        self.assertFalse(g.validation_summary(rows,bad)['passed'])
        self.assertFalse(g.validation_summary(rows,{})['passed'])

    def test_failed_reference_gate_prevents_credentials_and_api(self):
        with patch.object(g.base,'load',return_value={}), \
             patch.object(g,'validation_result',return_value={'passed':False}), \
             patch.object(g.base,'read_key') as key,patch.object(g.base,'execute_provider') as execute:
            with self.assertRaisesRegex(ValueError,'validation failed'):asyncio.run(g.run('unused','P1'))
            key.assert_not_called();execute.assert_not_called()


if __name__=='__main__':unittest.main()
