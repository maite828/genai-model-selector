import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from evaluation.experiment import mistral_quality as m

class MistralQualityChecks(unittest.TestCase):
    def controls(self):
        rows=[];assess={}
        for i in range(12):
            key=str(i);uncertain=i>=9;c=0 if i<3 else 3
            rows.append({'id':key,'expected':{'uncertain':uncertain,'c':c,'cov':3,'i':3,'cl_range':[2,3]}})
            assess[key]={'Q_IA':None if uncertain else .8,'scores':None if uncertain else {'c':c,'cov':3,'i':3,'cl':3,'critical_error':c==0},'verdict':{'reference_state':'missing' if uncertain else 'ok','reference_reason':'Missing reference' if uncertain else None}}
        return rows,assess
    def test_strict_gate_and_missing_scores_do_not_crash_or_pass(self):
        rows,a=self.controls();self.assertTrue(m.control_summary(rows,a)['passed'])
        a['0']['scores']=None;a['0']['Q_IA']=None
        result=m.control_summary(rows,a);self.assertFalse(result['passed']);self.assertEqual(result['eligible_ordinary'],8)
    def test_no_default_zero_or_fake_abstention_when_reply_absent(self):
        rows,_=self.controls();s=m.control_summary(rows,{})
        self.assertFalse(s['passed']);self.assertEqual(s['unusable_references_abstained'],0)
        self.assertEqual(s['central_error_controls_detected'],0)
    def test_every_axis_and_uncertain_reference_are_required(self):
        for part in ['c','cov','i','cl','reference']:
            rows,a=self.controls()
            if part=='reference':a['9']['verdict']['reference_reason']=None
            else:a['0']['scores'][part]=1
            self.assertFalse(m.control_summary(rows,a)['passed'])
    def test_fixed_four_case_batches_keep_all_ids(self):
        rows=[{'id':i} for i in range(120)];b=m.chunks(rows)
        self.assertEqual(len(b),30);self.assertEqual([x for chunk in b for x in chunk],rows)
        self.assertTrue(all(len(chunk)==4 for chunk in b));self.assertEqual(str(m.CAP),'0.048576')
    def test_request_has_explicit_public_paid_cap_and_4096_limit(self):
        req=m.JudgeRequest(prompt='Ficticio',privacy='public',allow_remote=True,max_cost=float(m.CAP),expected_format='json')
        self.assertEqual(req.output_tokens,4096);self.assertEqual(req.max_cost,.048576)
        with self.assertRaises(ValueError):m.JudgeRequest(prompt='x',output_tokens=4097)
    def test_changed_frozen_source_blocks_loading_before_inference(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp);(f/'plan.json').write_text(json.dumps({'version':'mistral-open-quality-v1','source_sha256':{}}))
            with patch.object(m,'readiness') as network:
                with self.assertRaises(ValueError):m.load(f)
                network.assert_not_called()
if __name__=='__main__':unittest.main()
