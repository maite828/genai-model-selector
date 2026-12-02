import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from catalogue import load_catalogue
from evaluation.experiment.phase_capture import phase_assignments,run_phase,digest
from evaluation.experiment.post_p1_freeze import validate_protocol,verify_estimated_cost,freeze_p2,ROOT
from evaluation.experiment.configuration import load_protocol


class FreezeProtocolTests(unittest.TestCase):
 def setUp(self):
  self.protocol=json.loads((ROOT/'evaluation/experiment/p2-protocol.json').read_text())
  self.pin=load_protocol();self.pin['allowed_splits']=['P2']
  self.cases=[{'id':f'P2-{task}-{i}','task':task,'prompt':'Public synthetic request','privacy':'public','allow_remote':False}
    for task in ('knowledge','reasoning','code','summary','writing') for i in range(5)]

 def test_frozen_rules_reject_retuning_and_p3_release(self):
  validate_protocol(self.protocol)
  for field,value in [('minimum_reference_quality',0),('release_P3',True),('allowed_capture_phases',['P2','P3'])]:
   p=copy.deepcopy(self.protocol);p[field]=value
   with self.assertRaises(ValueError):validate_protocol(p)

 def test_existing_attempt_cannot_be_frozen_retrospectively(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);journal=root/'data/experiment/post-P1/P2/capture-journal.jsonl'
   journal.parent.mkdir(parents=True);journal.write_text('')
   with self.assertRaises(ValueError):freeze_p2(root=root)
   self.assertFalse((root/'data/experiment/final-freeze.json').exists())

 def test_payloads_exclude_reference_and_preserve_json_and_pins(self):
  self.cases[0]['expected_json']={'answer':'SECRET_REFERENCE'}
  rows=phase_assignments(self.pin,self.cases,'P2')
  self.assertEqual(len(rows),50)
  self.assertNotIn('SECRET_REFERENCE',json.dumps(rows))
  json_rows=[r for r in rows if r['case_id']==self.cases[0]['id']]
  self.assertTrue(all(r['payload']['format']=='json' for r in json_rows))
  self.assertEqual({r['expected_model_digest'] for r in rows},{m['digest'] for m in self.pin['generators']})

 def test_cross_split_and_incomplete_unbalanced_or_remote_cases_rejected(self):
  for field,value in [('id','P3-secret'),('task','other'),('allow_remote',True),('privacy','internal')]:
   cases=copy.deepcopy(self.cases);cases[0][field]=value
   with self.assertRaises(ValueError):phase_assignments(self.pin,cases,'P2')
  with self.assertRaises(ValueError):phase_assignments(self.pin,self.cases[:-1],'P2')
  with self.assertRaises(ValueError):phase_assignments(self.pin,self.cases,'P1')

 def test_p2_only_gate_stops_before_reading_p3(self):
  with tempfile.TemporaryDirectory() as d,patch('evaluation.experiment.phase_capture.inspect_freeze',return_value={
      'ready':True,'allowed_phases':['P2'],'freeze_sha256':'test'}),patch('evaluation.experiment.phase_capture.capture.run_rows') as generate:
   result=run_phase('P3',root=Path(d))
  self.assertFalse(result['sealed_content_parsed']);self.assertEqual(result['new_attempts'],0);generate.assert_not_called()

 def test_estimated_cost_never_accepts_a_measured_claim_or_other_catalogue(self):
  cat=load_catalogue(ROOT/'config/catalogue.empirical.json')
  for receipt in [{'version':'accepted-estimated-cost-v1','cost_kind':'observed','measured_AC_energy':True},
                  {'version':'accepted-estimated-cost-v1','cost_kind':'estimated_scenario','measured_AC_energy':False,'catalogue_sha256':'wrong','allowed_phases':['P2']}]:
   with self.assertRaises(ValueError):verify_estimated_cost(receipt,cat)

 def test_cost_sources_are_checked_not_just_an_acceptance_boolean(self):
  cat=load_catalogue(ROOT/'config/catalogue.empirical.json')
  names=['data/experiment/p1_cost_scenarios/result.json','data/experiment/p1_cost_scenarios/adopted-approximation.json',
         'data/experiment/quality-selection.json','evaluation/evidence/catalogue-activation.json']
  with tempfile.TemporaryDirectory() as d:
   root=Path(d)
   for name in names:
    p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('{}')
   receipt={'version':'accepted-estimated-cost-v1','cost_kind':'estimated_scenario','measured_AC_energy':False,
      'catalogue_sha256':cat.digest,'allowed_phases':['P2'],'source_sha256':{name:digest(root/name) for name in names}}
   with patch('evaluation.experiment.p1_completion.selected',return_value={'rated':200}):
    self.assertTrue(verify_estimated_cost(receipt,cat,root=root))
    (root/names[0]).write_text('tampered')
    with self.assertRaises(ValueError):verify_estimated_cost(receipt,cat,root=root)
