import asyncio
import copy
import json
import unittest
from unittest.mock import patch
from evaluation.experiment import factual_judge as f


class FactualAssessmentTests(unittest.TestCase):
    def row(self):return next(r for r in f.validation_cases() if r['id']=='V-K-omit')
    def rating(self,row):
        return {'id':row['id'],'errors':[],'a':'110','f':'01','cl':3,'u':False,
                'why':['Hechos fieles','Falta el mostrador','Dos viñetas','Texto claro']}
    def parse(self,row,rating):return f.parse_batch(json.dumps({'rows':[rating]}),[row])[row['id']]

    def test_faithful_omission_reduces_coverage_without_factual_penalty(self):
        row=self.row();out=self.parse(row,self.rating(row))
        self.assertEqual((out['scores']['c'],out['scores']['cov'],out['scores']['i']),(3,2,2))
        self.assertIsNotNone(out['Q_IA'])

    def test_fabricated_error_quote_cannot_be_used_to_assign_quality(self):
        row=self.row();v=self.rating(row)
        v['errors']=[{'severity':'central','quote':'Nunca escrito','reference':'La ficha indica seis días','critical':True}]
        out=self.parse(row,v)
        self.assertIsNone(out['Q_IA']);self.assertIn('error_quote_not_in_response',out['eligibility_issues'])

    def test_error_severity_has_fixed_mapping_and_central_is_critical(self):
        row=self.row();v=self.rating(row)
        for severity,score in [('minor',2),('relevant',1),('central',0)]:
            v['errors']=[{'severity':severity,'quote':'6 días','reference':'Referencia de contraste sintética','critical':False}]
            out=self.parse(row,v);self.assertEqual(out['scores']['c'],score)
            self.assertEqual(out['scores']['critical_error'],severity=='central')

    def test_objective_format_overrides_are_explicit_and_do_not_rewrite_response(self):
        row=self.row();original=row['packet']['response'];v=self.rating(row);v['f']='11'
        out=self.parse(row,v)
        self.assertEqual(out['objective_format_overrides'],[0])
        self.assertEqual(out['scores']['i'],2)
        self.assertEqual(row['packet']['response'],original)

    def test_duplicate_id_noninteger_clarity_and_invalid_masks_rejected(self):
        row=self.row();v=self.rating(row)
        with self.assertRaises(ValueError):f.parse_batch(json.dumps({'rows':[v,v]}),[row])
        for key,value in [('cl',True),('a','11'),('f','abc')]:
            bad=copy.deepcopy(v);bad[key]=value
            with self.assertRaises(ValueError):self.parse(row,bad)

    def test_validation_requires_all_axes_all_errors_and_abstention(self):
        rows=f.validation_cases();assessments={}
        for r in rows:
            e=r['expected'];assessments[r['id']]={'Q_IA':None if e['uncertain'] else .9,
                'scores':{**{k:e.get(k,3) for k in ('c','cov','i')},'cl':3,'critical_error':e.get('critical_error',False)},
                'verdict':{'uncertain':e['uncertain']}}
        self.assertTrue(f.validation_summary(rows,assessments)['passed'])
        bad=copy.deepcopy(assessments);bad['V-K-omit']['scores']['c']=2
        self.assertFalse(f.validation_summary(rows,bad)['passed'])
        self.assertFalse(f.validation_summary(rows,{})['passed'])

    def test_failed_validation_blocks_provider_before_key_or_http(self):
        with patch.object(f.base,'load',return_value={}), \
             patch.object(f,'validation_result',return_value={'passed':False}), \
             patch.object(f.base,'read_key') as key,patch.object(f.base,'execute_provider') as execute:
            with self.assertRaisesRegex(ValueError,'validation failed'):asyncio.run(f.run('unused','P1'))
            key.assert_not_called();execute.assert_not_called()


if __name__=='__main__':unittest.main()
