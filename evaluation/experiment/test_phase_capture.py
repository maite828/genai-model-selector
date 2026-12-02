import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from evaluation.experiment.phase_capture import inspect_freeze,run_phase

class PhaseGuards(unittest.TestCase):
 def test_no_freeze_stops_before_material_read_or_model_execution(self):
  with tempfile.TemporaryDirectory() as d,patch('evaluation.experiment.phase_capture.capture.run_rows') as generate:
   for phase in ['P2','P3']:
    r=run_phase(phase,root=Path(d));self.assertEqual(r['status'],'blocked');self.assertFalse(r['sealed_content_parsed'])
   generate.assert_not_called()
 def test_invalid_freeze_does_not_authorize_capture(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'data/experiment/final-freeze.json';p.parent.mkdir(parents=True);p.write_text(json.dumps({'version':'fake','approved':True}))
   self.assertFalse(inspect_freeze(root=Path(d))['ready'])
 def test_bounds_and_split_reject_untrusted_actions(self):
  for phase,limit in [('P1',1),('P3',0),('P2',11),('P3',True)]:
   with self.assertRaises(ValueError):run_phase(phase,limit=limit)
 def test_p3_requires_completed_p2_before_loading_p3(self):
  with tempfile.TemporaryDirectory() as d,patch('evaluation.experiment.phase_capture.inspect_freeze',return_value={'ready':True,'freeze_sha256':'test'}):
   r=run_phase('P3',root=Path(d));self.assertEqual(r['blockers'],['P2_capture_and_frozen_adjustment_required']);self.assertFalse(r['sealed_content_parsed'])
 def test_authorized_p2_uses_fixed_payloads_and_a_separate_durable_plan(self):
  from contextlib import nullcontext
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);snap=root/'data/experiment/current';snap.mkdir(parents=True);(root/'evaluation/evidence').mkdir(parents=True)
   cases={'split':'P2','cases':[{'id':f'P2-{task}-{i:02d}','prompt':'Public synthetic input','task':task,'privacy':'public','allow_remote':False} for task in ('knowledge','reasoning','code','summary','writing') for i in range(5)]}
   (snap/'p2.cases.json').write_text(json.dumps(cases));(root/'evaluation/experiment').mkdir(parents=True);(root/'evaluation/experiment/local-protocol.json').write_text('{}')
   from evaluation.experiment.phase_capture import digest
   commitment={'file_sha256':{'p2.cases.json':digest(snap/'p2.cases.json')}}
   (snap/'commitment.json').write_text(json.dumps(commitment));(root/'evaluation/evidence/partitions-commitment.json').write_text(json.dumps(commitment))
   from evaluation.experiment.configuration import load_protocol
   original=load_protocol()
   with patch('evaluation.experiment.phase_capture.inspect_freeze',return_value={'ready':True,'freeze_sha256':'test'}),patch('evaluation.experiment.phase_capture.cfg.load_protocol',return_value=original),patch('evaluation.experiment.phase_capture.capture.capture_lock',return_value=nullcontext()),patch('evaluation.experiment.phase_capture.capture.run_rows',return_value=10) as generate:
    r=run_phase('P2',limit=10,root=root)
   self.assertEqual(r['new_attempts'],10);self.assertEqual(r['phase'],'P2');self.assertFalse(r['quality_evaluated'])
   self.assertEqual(len(generate.call_args.args[2]),10);self.assertEqual(generate.call_args.args[1]['allowed_splits'],['P2'])
   self.assertTrue((root/'data/experiment/post-P1/P2/plan.json').is_file())
   sent=generate.call_args.args[2]
   self.assertTrue(all(r['assignment_id'].startswith('P2-') for r in sent))
   self.assertEqual(sent[0]['payload']['options'],original['generation']['options'])
   self.assertEqual([r['generator_slot'] for r in sent[:4]],['A','B','B','A'])
