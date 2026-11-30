"""Direct trials must preserve privacy, quota and metadata-only persistence."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
from fastapi.testclient import TestClient
from pydantic import ValidationError

import app
from catalogue import CATALOGUE
from connections import connection_profiles
from direct import DirectRequest, available_models, execute_direct
from external import load_external
from test_external import fixtures


def body(destination='mistral-paid', **values):
    return DirectRequest(destination_id=destination, request={'prompt':'Fictional public input', 'privacy':'public',
                         'allow_remote':True, 'output_tokens':64, **values})


class InventoryTests(unittest.TestCase):
    def test_saved_profile_is_visible_but_never_enabled_for_wsm_or_key_exposed(self):
        active=load_external('config/external.json')
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'data').mkdir()
            (root/'data/mistral.external.json').write_text(Path('config/mistral.example.json').read_text())
            key=root/'data/mistral.key';key.write_text('fictional-private-value');key.chmod(0o600)
            with patch.dict(os.environ,{},clear=True):
                rows=connection_profiles(active,CATALOGUE,root=root,active_path=root/'config/external.json')
            m=next(r for r in rows if r['id']=='mistral')
            self.assertFalse(m['active']);p=m['providers'][0]
            self.assertFalse(p['ready']);self.assertFalse(p['connection_test_ready'])
            self.assertEqual(p['credential_state'],'saved')
            self.assertNotIn('fictional-private-value',json.dumps(rows));self.assertNotIn('key_env',json.dumps(rows))

    def test_broken_profile_fails_closed_without_raw_validation_error(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'data').mkdir();(root/'data/mistral.external.json').write_text('private-invalid-text')
            rows=connection_profiles(load_external('config/external.json'),CATALOGUE,root=root)
            m=next(r for r in rows if r['id']=='mistral')
            self.assertEqual(m['state'],'invalid');self.assertEqual(m['providers'],[])
            self.assertNotIn('private-invalid-text',json.dumps(rows))

    def test_direct_form_rejects_agent_and_quality_criteria(self):
        for fields in [{'analysis_mode':'agent'},{'min_quality':.5}]:
            with self.assertRaises(ValidationError):body(**fields)


class DirectTests(unittest.IsolatedAsyncioTestCase):
    async def test_privacy_blocks_before_credential_loading_or_transport(self):
        for fields in [{'privacy':'sensitive'}, {'privacy':'internal'}, {'allow_remote':False},
                       {'prompt':'Luis Romero cobra 2300 euros al mes.'}]:
            with patch('direct.remote_profile') as get,patch('direct.execute_provider') as send:
                record,text,status=await execute_direct(body(**fields),'unused-ledger')
            self.assertEqual(status,409);get.assert_not_called();send.assert_not_called()
            self.assertNotIn(body(**fields).request.prompt,json.dumps(record))

    async def test_disabled_provider_cannot_send(self):
        c=load_external('config/mistral.example.json');p=c.providers[0]
        with patch('direct.remote_profile',return_value=(c,p,lambda:'synthetic-key')),patch('direct.execute_provider') as send,patch.dict(os.environ,{},clear=True):
            record,text,status=await execute_direct(body(),'unused-ledger')
        self.assertEqual(status,409);send.assert_not_called()
        self.assertEqual(record['execution']['reason'],'external_disabled')

    async def test_paid_budget_exhaustion_preserved_in_shared_ledger(self):
        _,c,_=fixtures();p=c.providers[0];c=c.model_copy(update={'budget_eur':__import__('decimal').Decimal('.001')})
        with tempfile.TemporaryDirectory() as d,patch('direct.remote_profile',return_value=(c,p,lambda:'synthetic-key')),patch.dict(os.environ,{},clear=True),patch('external.httpx.AsyncClient') as client:
            record,text,status=await execute_direct(body(),Path(d)/'ledger.sqlite')
        self.assertEqual(status,409);self.assertEqual(record['execution']['reason'],'budget_exhausted_or_duplicate');client.assert_not_called()

    async def test_same_transport_receives_selected_provider_and_no_wsm_is_invoked(self):
        _,c,_=fixtures();p=c.providers[0]
        async def send(record,request,config,provider,ledger):
            self.assertIs(provider,p);self.assertEqual(config,c)
            record['execution']={'status':'completed','model':p.model};return 'Fictional answer',200
        with patch('direct.remote_profile',return_value=(c,p,lambda:'synthetic-key')),patch('direct.execute_provider',side_effect=send),patch.dict(os.environ,{},clear=True):
            record,text,status=await execute_direct(body(),'shared-ledger')
        self.assertEqual(status,200);self.assertEqual(record['selection_method'],'manual')
        self.assertNotIn('Fictional answer',json.dumps(record));self.assertNotIn('Fictional public input',json.dumps(record))

    async def test_local_trial_has_one_model_no_retry_and_no_synthetic_scores_saved(self):
        async def execute(record,request,bindings,endpoint,policy):
            self.assertEqual(bindings,{'ollama:test:latest':'test:latest'})
            self.assertEqual((policy.retries_per_model,policy.max_models),(0,1))
            record['execution']={'status':'completed'};return 'Local fictional answer',200
        with patch('direct.execute_local',side_effect=execute):
            record,text,status=await execute_direct(body('ollama:test:latest',privacy='sensitive'),'unused-ledger')
        self.assertEqual(status,200);self.assertNotIn('score',record['selected']);self.assertNotIn('cost',record['selected'])
        self.assertNotIn('Local fictional answer',json.dumps(record))

    async def test_unknown_remote_destination_is_rejected(self):
        record,text,status=await execute_direct(body('user-supplied-endpoint'),'unused-ledger')
        self.assertEqual(status,409);self.assertEqual(record['execution']['reason'],'destination_not_configured')

    async def test_installed_cloud_alias_not_presented_as_local(self):
        client=MagicMock();client.get=AsyncMock(return_value=httpx.Response(200,json={'models':[
            {'name':'actual:latest'},{'name':'alias:latest','remote_host':'example.org'},{'name':'model-cloud'}]},request=httpx.Request('GET','http://127.0.0.1:11434/api/tags')))
        context=MagicMock();context.__aenter__=AsyncMock(return_value=client);context.__aexit__=AsyncMock(return_value=False)
        with patch('direct.httpx.AsyncClient',return_value=context),patch('direct.connection_profiles',return_value=[]):
            rows=await available_models(load_external('config/external.json'))
        self.assertEqual([x['id'] for x in rows['models']],['ollama:actual:latest'])


class DirectApiTests(unittest.TestCase):
    def test_session_protection_and_no_prompt_or_answer_in_history(self):
        record={'id':'synthetic-id','purpose':'direct_trial','execution':{'status':'completed'}}
        with tempfile.TemporaryDirectory() as d,patch.object(app,'DB_PATH',Path(d)/'history.sqlite'),patch.object(app,'execute_direct',new=AsyncMock(return_value=(record,'synthetic-answer',200))):
            client=TestClient(app.app)
            self.assertEqual(client.post('/api/direct/execute',json=body().model_dump()).status_code,403)
            result=client.post('/api/direct/execute',json=body().model_dump(),headers={'X-Session-Token':app.TOKEN})
            self.assertEqual(result.status_code,200);self.assertEqual(result.json()['response'],'synthetic-answer')
            history=client.get('/api/history').json();self.assertEqual(history,[record])
            self.assertNotIn('Fictional public input',json.dumps(history));self.assertNotIn('synthetic-answer',json.dumps(history))
