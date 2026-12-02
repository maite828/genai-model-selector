import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock,patch
from evaluation.experiment import p3_quality as q,p3_completion as c
from evaluation.experiment.configuration import sha

class P3QualityTests(unittest.IsolatedAsyncioTestCase):
 async def test_unrelated_phase_cannot_read_or_send(self):
  with patch.object(q,'load') as load:
   with self.assertRaises(ValueError):await q.run(phase='P2',executor=AsyncMock())
   load.assert_not_called()
 async def test_failed_controls_block_before_provider_or_paid_call(self):
  with tempfile.TemporaryDirectory() as d,patch.object(q,'load',return_value={}),patch.object(q,'gate',return_value={'passed':False}),patch.object(q.parent,'provider') as provider:
   send=AsyncMock()
   with self.assertRaises(ValueError):await q.run(Path(d),'P3',executor=send)
   provider.assert_not_called();send.assert_not_awaited()
 async def test_unresolved_marker_prevents_replay(self):
  with tempfile.TemporaryDirectory() as d,patch.object(q,'load',return_value={}):
   folder=Path(d);(folder/'active-CONTROL-001.json').write_text('{}');send=AsyncMock()
   with self.assertRaises(ValueError):await q.run(folder,'CONTROL',executor=send)
   send.assert_not_awaited()
 def test_release_failure_blocks_before_loading_cases_or_credentials(self):
  with tempfile.TemporaryDirectory() as d,patch.object(q,'capture_report',return_value={'ready':False,'attempted':150,'remaining':0,'quality_scored':0}),patch.object(q.parent,'provider') as provider:
   with self.assertRaises(ValueError):q.prepare(Path(d)/'new')
   provider.assert_not_called()
 def test_only_public_synthetic_open_content_can_leave_device(self):
  case={'privacy':'sensitive','public_synthetic':True,'task':'summary'}
  with self.assertRaises(ValueError):q.open_packet(case,'private','OPEN-001')
  case.update(privacy='public',public_synthetic=False)
  with self.assertRaises(ValueError):q.open_packet(case,'private','OPEN-001')
 def test_public_count_or_grade_tampering_is_not_verified(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);folder=root/'data/experiment/post-P1/P3-quality';public=root/'evaluation/evidence'
   folder.mkdir(parents=True);public.mkdir(parents=True);grades=folder/'grades.json';grades.write_text('[]')
   v={'version':c.VERSION,'summary':{'planned':150,'rated':149,'unrated':1},'source_sha256':{},'grading_plan_source_sha256':{},'grades_sha256':sha(grades)}
   for p in (folder/'result.json',public/'p3-quality.json'):p.write_text(json.dumps(v))
   self.assertEqual(c.public_status(root=root)['rated'],149)
   changed=copy.deepcopy(v);changed['summary']['rated']=150;(public/'p3-quality.json').write_text(json.dumps(changed))
   self.assertIsNone(c.public_status(root=root))
   (public/'p3-quality.json').write_text(json.dumps(v));grades.write_text('[1]');self.assertIsNone(c.public_status(root=root))
