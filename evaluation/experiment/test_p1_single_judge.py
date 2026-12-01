import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch
from decimal import Decimal
from evaluation.experiment import p1_single_judge as m

class SingleJudgeTests(unittest.TestCase):
 def test_judge_budget_does_not_change_ordinary_request_limit(self):
  self.assertEqual(m.JudgeRequest(prompt='Ficticio').output_tokens,16384)
  with self.assertRaises(ValueError):m.RouteRequest(prompt='x',output_tokens=4097)
  self.assertEqual(132*m.CAP,Decimal('14.692128'))
 def test_missing_or_changed_frozen_version_blocks_before_network(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'plan.json').write_text('{"version":"unexpected"}')
   with patch.object(m,'provider') as send:
    with self.assertRaises(ValueError):m.load(p)
    send.assert_not_called()

class SingleJudgeJournalTests(unittest.IsolatedAsyncioTestCase):
 async def asyncSetUp(self):
  self.lock_workspace=tempfile.TemporaryDirectory()
  self.lock_patch=patch.object(m.capture,'ROOT',Path(self.lock_workspace.name));self.lock_patch.start()
 async def asyncTearDown(self):
  self.lock_patch.stop();self.lock_workspace.cleanup()
 def fixture(self,folder):
  rows=[{'id':'r1'},{'id':'r2'}]
  entries=[{'key':f'P1-{i:03d}','id':r['id'],'text':'synthetic','sha256':hashlib.sha256(b'synthetic').hexdigest()} for i,r in enumerate(rows,1)]
  for name,value in [('packets.json',rows),('payloads.json',{'P1':entries})]:(folder/name).write_text(json.dumps(value))
  config=SimpleNamespace(budget_eur=None)
  provider=SimpleNamespace(candidate_id='judge',model='synthetic-model',model_dump=lambda **kw:{'model':'synthetic-model'})
  return {'provider':{'model':'synthetic-model'}},config,provider
 async def test_complete_records_cannot_be_replayed_and_one_item_per_call(self):
  with tempfile.TemporaryDirectory() as d:
   f=Path(d);plan,config,provider=self.fixture(f);calls=[]
   async def execute(record,request,c,p,ledger,*,capture_payload):
    calls.append(record['id']);capture_payload({'model':'synthetic-model'});record['execution']={'status':'completed','outcome_unknown':False};return '{}',200
   with patch.object(m,'load',return_value=plan),patch.object(m,'provider',return_value=(config,provider)),patch.object(m,'gate',return_value={'passed':True}),patch.object(m,'parse',side_effect=lambda text,row:{row['id']:{'Q_IA':.5}}):
    self.assertEqual(await m.run(f,'P1',executor=execute),2)
    self.assertEqual(await m.run(f,'P1',executor=execute),0)
   self.assertEqual(len(calls),2);self.assertEqual(len(set(calls)),2);self.assertFalse(list(f.glob('active-*.json')))
 async def test_unknown_attempt_leaves_marker_and_stops_future_dispatch(self):
  with tempfile.TemporaryDirectory() as d:
   f=Path(d);plan,config,provider=self.fixture(f);calls=[]
   async def execute(record,request,c,p,ledger,*,capture_payload):
    calls.append(record['id']);record['execution']={'status':'failed','outcome_unknown':True,'reason':'timeout'};return None,504
   with patch.object(m,'load',return_value=plan),patch.object(m,'provider',return_value=(config,provider)),patch.object(m,'gate',return_value={'passed':True}):
    with self.assertRaises(ValueError):await m.run(f,'P1',executor=execute)
    self.assertTrue(list(f.glob('active-*.json')))
    with self.assertRaises(ValueError):await m.run(f,'P1',executor=execute)
   self.assertEqual(len(calls),1)
 async def test_failed_controls_never_start_p1(self):
  with tempfile.TemporaryDirectory() as d:
   f=Path(d);plan,config,provider=self.fixture(f)
   with patch.object(m,'load',return_value=plan),patch.object(m,'gate',return_value={'passed':False}),patch.object(m,'provider') as send:
    with self.assertRaises(ValueError):await m.run(f,'P1')
    send.assert_not_called()
