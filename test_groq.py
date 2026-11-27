"""Free-plan controls use fictional credentials and intercepted HTTP only."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import httpx

from catalogue import CATALOGUE, load_catalogue
from external import (blockers, execute_external, load_external, readiness, reserve_free,
                      test_free_connection as connection_check)
from router import route
from test_external import fixtures, completion
from groq_setup import private_write


class FreeQuotaTests(unittest.TestCase):
    def test_preset_has_no_synthetic_quality_and_no_active_credentials(self):
        config = load_external('config/groq.free.json')
        catalogue = load_catalogue('config/catalogue.groq.template.json')
        self.assertEqual(config.budget_eur, 0)
        self.assertFalse(config.enabled)
        self.assertEqual(config.catalogue_sha256, catalogue.digest)
        self.assertTrue(all(v is None for v in catalogue.models[-1].quality.values()))
        self.assertEqual(catalogue.models[-1].eur_per_1k, 0)
        self.assertFalse(readiness(config, catalogue)['providers'][0]['connection_test_ready'])

    def test_daily_interval_total_and_duplicates_persist(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'ledger.sqlite'
            self.assertTrue(reserve_free(path,'a',2,3,30,now=100000))
            self.assertFalse(reserve_free(path,'b',2,3,30,now=100010))
            self.assertTrue(reserve_free(path,'b',2,3,30,now=100031))
            self.assertFalse(reserve_free(path,'c',2,3,30,now=100062))
            self.assertFalse(reserve_free(path,'a',2,3,30,now=200000))
            self.assertTrue(reserve_free(path,'c',2,3,30,now=200000))
            self.assertFalse(reserve_free(path,'d',2,3,30,now=300000))

    def test_concurrent_attempts_cannot_bypass_interval(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'ledger.sqlite'
            with ThreadPoolExecutor(2) as pool:
                results=list(pool.map(lambda i:reserve_free(path,str(i),20,100,30,now=100000),range(2)))
            self.assertEqual(sum(results),1)

    def test_key_file_permissions_and_ignored_location(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'groq.key'
            private_write(path,'fictional-unit-test-secret')
            self.assertEqual(path.stat().st_mode & 0o777,0o600)
            self.assertEqual(path.read_text(),'fictional-unit-test-secret')


class GroqExecutionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.ledger=Path(self.temp.name)/'ledger.sqlite'
        self.catalogue,unused,self.request=fixtures()
        config=load_external('config/groq.free.json')
        self.config=config.model_copy(update={'enabled':True,'free_plan_confirmed_at':datetime.now(timezone.utc),
                                               'catalogue_sha256':self.catalogue.digest})
        self.env=patch.dict(os.environ,{'GROQ_API_KEY':'fictional-key-only'})
        self.env.start()

    def tearDown(self):
        self.env.stop();self.temp.cleanup()

    def mock_transport(self,handler):
        real=httpx.AsyncClient
        return patch('external.httpx.AsyncClient',side_effect=lambda **kw:real(transport=httpx.MockTransport(handler),**kw))

    async def execute(self,config):
        result=route(self.request,self.catalogue)
        text,status=await execute_external(result,self.request,config,self.catalogue,self.ledger)
        return result,text,status

    async def test_zero_budget_explicit_free_route_succeeds_without_paid_fallback(self):
        calls=[]
        def handler(req):
            body=json.loads(req.content);calls.append(body)
            self.assertEqual(str(req.url),'https://api.groq.com/openai/v1/chat/completions')
            self.assertEqual(body['model'],'openai/gpt-oss-120b')
            self.assertFalse(body['include_reasoning'])
            return httpx.Response(200,json=completion())
        with self.mock_transport(handler):
            result,text,status=await self.execute(self.config)
        self.assertEqual(status,200)
        self.assertEqual(len(calls),1)
        self.assertEqual(result['execution']['reserved_eur'],0)
        self.assertNotIn('fictional-key-only',json.dumps(result))

    async def test_unconfirmed_expired_or_future_plan_never_contacts_groq(self):
        for date in (None,datetime.now(timezone.utc)-timedelta(days=8),datetime.now(timezone.utc)+timedelta(days=1)):
            with patch('external.httpx.AsyncClient') as client:
                result,text,status=await self.execute(self.config.model_copy(update={'free_plan_confirmed_at':date}))
                self.assertEqual(status,409);client.assert_not_called()

    async def test_other_endpoint_model_or_price_cannot_bypass_zero_budget(self):
        p=self.config.providers[0]
        for change in ({'endpoint':'https://other.example.org/chat'}, {'model':'another-model'},
                       {'input_eur_per_million':Decimal('1')}):
            config=self.config.model_copy(update={'providers':[p.model_copy(update=change)]})
            with patch('external.httpx.AsyncClient') as client:
                result,text,status=await self.execute(config)
                self.assertEqual(status,409);client.assert_not_called()

    async def test_connection_check_uses_only_fixed_public_prompt_not_synthetic_scores(self):
        calls=[]
        def handler(req):
            calls.append(json.loads(req.content))
            return httpx.Response(200,json=completion(choices=[{'finish_reason':'stop','message':{'content':'{"estado":"LISTO"}'}}]))
        with self.mock_transport(handler):
            record,text,status=await connection_check(self.config,self.ledger)
        self.assertEqual(status,200)
        self.assertEqual(calls[0]['messages'][0]['content'],'Devuelve solo este objeto JSON: {"estado":"LISTO"}.')
        self.assertIsNone(record['selected'])
        self.assertNotIn('score',json.dumps(record))
        self.assertNotIn('estado',json.dumps(record))
        self.assertEqual(record['status'],'connection_test')

    async def test_rate_limit_counts_attempt_and_never_retries(self):
        calls=[]
        def handler(req):calls.append(req);return httpx.Response(429,json={'error':'private provider details'})
        with self.mock_transport(handler):
            result,text,status=await self.execute(self.config)
        self.assertEqual(status,502);self.assertEqual(len(calls),1)
        with patch('external.httpx.AsyncClient') as client:
            result,text,status=await self.execute(self.config)
            self.assertEqual(status,409);client.assert_not_called()
        self.assertEqual(result['execution']['reason'],'free_quota_interval_or_duplicate')


if __name__=='__main__':unittest.main()
