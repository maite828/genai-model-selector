import asyncio
from copy import deepcopy
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

import httpx

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('calibration_capture',HERE/'capture.py')
cap=importlib.util.module_from_spec(spec);spec.loader.exec_module(cap)
from evaluation.calibration.prepare import prepare
from external import load_external
from router import RouteRequest


class CaptureTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.out=prepare(Path(self.temp.name)/'prepared')
    def tearDown(self):self.temp.cleanup()

    async def test_dry_run_has_no_network_or_key_reads(self):
        with patch('httpx.AsyncClient') as client,patch.object(cap,'read_key') as key:
            result=await cap.capture(self.out,list(cap.MODELS),25)
            self.assertEqual(result['pending'],75);client.assert_not_called()
            key.assert_not_called()
            self.assertFalse((self.out/'capture_manifest.json').exists())

    async def test_modified_requests_are_rejected(self):
        p=self.out/'requests.jsonl';p.write_text(p.read_text().replace('Ficha ficticia','Solucion secreta',1))
        with self.assertRaises(ValueError):await cap.capture(self.out,list(cap.MODELS),1)

    async def test_unfinished_intent_cannot_be_replayed(self):
        row=json.loads((self.out/'RESTRINGIDO_execution_plan.json').read_text())[0]
        cap.append(self.out/'RESTRINGIDO_capture_journal.jsonl',{'event':'started','response_id':row['response_id']})
        with self.assertRaises(RuntimeError):await cap.capture(self.out,list(cap.MODELS),1)

    async def test_resume_skips_completed_and_review_packets_hide_identity(self):
        fake=AsyncMock(return_value={'status':'completed','response':'Visible test answer','done_reason':'stop',
                                     'model_digest':'test-digest','outcome_unknown':False})
        with patch.object(cap,'local_capture',fake):
            first=await cap.capture(self.out,['local-small'],2,True)
            first_snapshot=self.out/first['latest_review_snapshot']
            second=await cap.capture(self.out,['local-small'],2,True)
        self.assertEqual(fake.await_count,4)
        records=cap.lines(self.out/'RESTRINGIDO_responses.jsonl')
        self.assertEqual(len({r['response_id'] for r in records}),4)
        self.assertEqual(second['captured_responses'],4)
        self.assertTrue(first_snapshot.exists())
        anonymous=json.loads((self.out/second['latest_review_snapshot']/'evaluacion_Maite/respuestas_anonimas.json').read_text())
        self.assertEqual(sum(r['status']=='not_executed' for r in anonymous),71)
        self.assertNotIn('test-digest',json.dumps(anonymous))
        self.assertNotIn('requested_model',json.dumps(anonymous))

    async def test_timeout_stops_local_lane_and_preserves_failure(self):
        fake=AsyncMock(side_effect=TimeoutError)
        with patch.object(cap,'local_capture',fake):
            state=await cap.capture(self.out,['local-small','local-large'],25,True)
        self.assertEqual(fake.await_count,1)
        self.assertEqual(state['statuses'],{'timeout':1})
        self.assertTrue(cap.lines(self.out/'RESTRINGIDO_responses.jsonl')[0]['outcome_unknown'])

    async def test_cloud_alias_is_rejected_before_generation(self):
        calls=[]
        def handler(req):
            calls.append(str(req.url))
            return httpx.Response(200,json={'models':[{'name':'alias','digest':'d','remote_host':'cloud'}]} if req.url.path=='/api/tags' else {})
        real=httpx.AsyncClient
        with patch('httpx.AsyncClient',side_effect=lambda **kw:real(transport=httpx.MockTransport(handler),**kw)):
            with self.assertRaises(ValueError):await cap.local_capture(RouteRequest(prompt='x'),'alias',None)
        self.assertFalse(any(c.endswith('/api/generate') for c in calls))

    async def test_groq_capture_retains_truncated_text_without_operational_success(self):
        config=load_external(cap.ROOT/'config/groq.free.json').model_copy(update={'enabled':True,'free_plan_confirmed_at':datetime.now(timezone.utc)})
        real=httpx.AsyncClient
        def handler(req):return httpx.Response(200,json={'model':'openai/gpt-oss-120b','choices':[{'finish_reason':'length','message':{'content':'Partial output'}}],'usage':{'prompt_tokens':3,'completion_tokens':512}})
        with patch.dict(os.environ,{'GROQ_API_KEY':'fictional-test-key'}),patch.object(cap,'LEDGER',Path(self.temp.name)/'quota.sqlite'), \
             patch('httpx.AsyncClient',side_effect=lambda **kw:real(transport=httpx.MockTransport(handler),**kw)):
            result=await cap.remote_capture(RouteRequest(prompt='Texto publico ficticio',privacy='public',allow_remote=True),config,'one')
        self.assertEqual(result['status'],'invalid')
        self.assertEqual(result['response'],'Partial output')
        self.assertEqual(result['done_reason'],'length')
        self.assertNotIn('fictional-test-key',json.dumps(result))


if __name__=='__main__':unittest.main()
