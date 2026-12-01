"""Offline contract and policy checks. All provider responses are synthetic."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from decimal import Decimal
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient
from pydantic import ValidationError

import app
from catalogue import CATALOGUE, Catalogue
from external import (ChatCompletions, ExternalConfig, Provider, execute_external,
                      load_external, readiness, reserve)
from execution import InvalidOutput
from router import RouteRequest, route


def fixtures():
    raw = CATALOGUE.model_dump()
    raw.update(mode='empirical', active_criteria=['quality', 'cost'])
    for model in raw['models']:
        model['evidence'] = {k: {'kind': 'observed', 'reference': 'unittest-only-fiction'}
                             for k in ('quality', 'cost', 'emissions')}
        model['quality_samples'] = {k: 20 for k in model['quality']}
    catalogue = Catalogue.model_validate(raw)
    provider = Provider(id='test-provider', candidate_id='remote', endpoint='https://provider.invalid/v1/chat/completions',
                        model='test-model', key_env='TFM_TEST_EXTERNAL_KEY', input_token_ceiling=8192,
                        output_token_ceiling=2048, input_eur_per_million='1', output_eur_per_million='2',
                        pricing_reference='unittest-only-fiction', json_mode=True)
    # Use a non-placeholder public hostname, but ALWAYS intercept it with MockTransport.
    provider = provider.model_copy(update={'endpoint': 'https://api.example.org/v1/chat/completions'})
    config = ExternalConfig(enabled=True, budget_eur='.02', budget_period='unit-test',
                            catalogue_sha256=catalogue.digest, providers=[provider])
    request = RouteRequest(prompt='Public fictional test', privacy='public', allow_remote=True,
                           min_quality=.93, profile='quality', output_tokens=64)
    return catalogue, config, request


def completion(**updates):
    data = {'model': 'test-model-version', 'choices': [{'finish_reason': 'stop',
            'message': {'role': 'assistant', 'content': 'External fictional answer'}}],
            'usage': {'prompt_tokens': 12, 'completion_tokens': 4}}
    data.update(updates)
    return data


class ConfigurationTests(unittest.TestCase):
    def test_shipped_configs_cannot_send_or_expose_keys(self):
        for name in ('external.json', 'external.example.json'):
            config = load_external(Path(__file__).parent/'config'/name)
            status = readiness(config, CATALOGUE)
            self.assertFalse(config.enabled)
            self.assertEqual(config.budget_eur, 0)
            self.assertFalse(status['network_probe_performed'])
            self.assertTrue(all(not p['ready'] for p in status['providers']))
            self.assertNotIn('key_env', json.dumps(status))

    def test_invalid_endpoints_and_duplicate_bindings_rejected(self):
        catalogue, config, request = fixtures()
        raw = config.providers[0].model_dump()
        for endpoint in ('http://example.org/v1/chat/completions', 'https://user:pass@example.org/x',
                         'https://127.0.0.1/x', 'https://localhost/x', 'https://example.org/x?key=secret'):
            with self.assertRaises(ValidationError): Provider.model_validate({**raw, 'endpoint': endpoint})
        with self.assertRaises(ValidationError):
            ExternalConfig(providers=[config.providers[0], config.providers[0]])

    def test_accounting_persists_and_never_over_reserves_concurrently(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/'ledger.sqlite'
            self.assertTrue(reserve(path, 'period', 'first', 5, 10))
            self.assertFalse(reserve(path, 'period', 'first', 5, 10))
            with ThreadPoolExecutor(2) as pool:
                outcomes = list(pool.map(lambda i: reserve(path, 'period', str(i), 5, 10), range(2)))
            self.assertEqual(sum(outcomes), 1)
            self.assertFalse(reserve(path, 'period', 'after-restart', 1, 10))

    def test_unlimited_cap_keeps_existing_reservations_and_duplicate_guard(self):
        import sqlite3
        from contextlib import closing
        with tempfile.TemporaryDirectory() as directory:
            ledger=Path(directory)/'ledger.sqlite'
            self.assertTrue(reserve(ledger,'project','old',5_000_000,5_000_000))
            self.assertFalse(reserve(ledger,'project','capped',1,5_000_000))
            self.assertTrue(reserve(ledger,'project','new',20_000_000,None))
            self.assertFalse(reserve(ledger,'project','new',20_000_000,None))
            with closing(sqlite3.connect(ledger)) as c:
                self.assertEqual(c.execute('SELECT SUM(micro_eur) FROM remote_reservations').fetchone()[0],25_000_000)

    def test_unlimited_readiness_is_explicit_null_and_cannot_enable_free_spending(self):
        from external import blockers
        catalogue,config,_=fixtures()
        config=config.model_copy(update={'budget_eur':None})
        with patch.dict(os.environ,{'TFM_TEST_EXTERNAL_KEY':'synthetic'}):
            report=readiness(config,catalogue)
            self.assertIsNone(report['budget_eur']);self.assertTrue(report['project_budget_unlimited'])
            self.assertTrue(report['providers'][0]['ready'])
            reasons=blockers(config.model_copy(update={'mode':'free_only'}),catalogue,config.providers[0])
            self.assertIn('free_mode_requires_zero_budget',reasons)

    def test_output_parameter_and_optional_features_are_configurable(self):
        catalogue, config, request = fixtures()
        provider = config.providers[0]
        adapter = ChatCompletions()
        body = adapter.payload(provider, request)
        self.assertEqual(body['max_tokens'], 64)
        self.assertNotIn('temperature', body)
        provider = provider.model_copy(update={'output_parameter': 'max_completion_tokens', 'temperature': 0})
        body = adapter.payload(provider, request.model_copy(update={'expected_format': 'json'}))
        self.assertNotIn('max_tokens', body)
        self.assertEqual(body['response_format'], {'type': 'json_object'})
        self.assertEqual(body['temperature'], 0)

    def test_refusals_tools_truncation_empty_and_invalid_usage_are_rejected(self):
        adapter = ChatCompletions()
        for choice in ({'finish_reason': 'length', 'message': {'content': 'partial'}},
                       {'finish_reason': 'stop', 'message': {'content': ''}},
                       {'finish_reason': 'stop', 'message': {'content': 'x', 'refusal': 'refused'}},
                       {'finish_reason': 'tool_calls', 'message': {'tool_calls': [{}]}}):
            with self.assertRaises(InvalidOutput): adapter.parse(completion(choices=[choice]), 'text')
        for usage in ({'prompt_tokens': -1}, {'completion_tokens': True}):
            with self.assertRaises(InvalidOutput): adapter.parse(completion(usage=usage), 'text')
        self.assertIsNone(adapter.parse(completion(usage=None), 'text').input_tokens)


class ExternalExecutionTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.ledger = Path(self.directory.name)/'budget.sqlite'
        self.catalogue, self.config, self.request = fixtures()
        self.result = route(self.request, self.catalogue)
        self.environment = patch.dict(os.environ, {'TFM_TEST_EXTERNAL_KEY': 'secret-unit-test-key'})
        self.environment.start()

    def tearDown(self):
        self.environment.stop()
        self.directory.cleanup()

    async def call(self, config=None, request=None, result=None):
        return await execute_external(result or self.result, request or self.request,
                                      config or self.config, self.catalogue, self.ledger)

    def transport(self, handler):
        real_client = httpx.AsyncClient
        return patch('external.httpx.AsyncClient', side_effect=lambda **kwargs:
                     real_client(transport=httpx.MockTransport(handler), **kwargs))

    async def test_unlimited_project_still_enforces_per_request_reservation(self):
        from external import execute_provider
        config=self.config.model_copy(update={'budget_eur':None})
        decision={'id':'unlimited-request-test','trace':[]}
        with patch('external.httpx.AsyncClient') as client:
            text,status=await execute_provider(decision,self.request.model_copy(update={'max_cost':0}),config,config.providers[0],self.ledger)
        self.assertEqual(status,409);self.assertEqual(decision['execution']['reason'],'request_budget_insufficient_for_reservation')
        client.assert_not_called()

    async def test_zero_budget_and_disabled_never_open_client(self):
        for config in (self.config.model_copy(update={'budget_eur': Decimal(0)}),
                       self.config.model_copy(update={'enabled': False})):
            with patch('external.httpx.AsyncClient') as client:
                self.assertEqual((await self.call(config=config))[1], 409)
                client.assert_not_called()
        self.assertFalse(self.ledger.exists())

    async def test_privacy_and_missing_opt_in_block_even_a_remote_decision(self):
        for change in ({'privacy': 'internal'}, {'privacy': 'sensitive'}, {'allow_remote': False}):
            with patch('external.httpx.AsyncClient') as client:
                self.assertEqual((await self.call(request=self.request.model_copy(update=change)))[1], 409)
                client.assert_not_called()
        self.result['analysis']['local_only'] = True
        with patch('external.httpx.AsyncClient') as client:
            self.assertEqual((await self.call())[1], 409)
            client.assert_not_called()

    async def test_catalogue_mismatch_prices_and_credentials_block(self):
        variants = [self.config.model_copy(update={'catalogue_sha256': '0'*64}),
                    self.config.model_copy(update={'providers': [self.config.providers[0].model_copy(update={'input_eur_per_million': None})]})]
        for config in variants:
            with patch('external.httpx.AsyncClient') as client:
                self.assertEqual((await self.call(config=config))[1], 409)
                client.assert_not_called()
        with patch.dict(os.environ, {'TFM_TEST_EXTERNAL_KEY': ''}), patch('external.httpx.AsyncClient') as client:
            self.assertEqual((await self.call())[1], 409)
            client.assert_not_called()

    async def test_success_has_usage_but_no_content_or_credentials_in_trace(self):
        captured = []
        def handler(request):
            captured.append(request)
            return httpx.Response(200, json=completion())
        with self.transport(handler):
            text, status = await self.call()
        self.assertEqual((text, status), ('External fictional answer', 200))
        self.assertEqual(len(captured), 1)
        self.assertEqual(captured[0].headers['Authorization'], 'Bearer secret-unit-test-key')
        self.assertEqual(json.loads(captured[0].content)['messages'][0]['content'], self.request.prompt)
        self.assertEqual(self.result['execution']['output_tokens'], 4)
        self.assertIsNone(self.result['execution']['cost_actual_eur'])
        self.assertNotIn(text, json.dumps(self.result))
        self.assertNotIn('secret-unit-test-key', json.dumps(self.result))
        self.assertNotIn(self.request.prompt, json.dumps(self.result))

    async def test_api_key_auth_and_json_normalization(self):
        provider = self.config.providers[0].model_copy(update={'auth': 'api-key'})
        config = self.config.model_copy(update={'providers': [provider]})
        def handler(request):
            self.assertEqual(request.headers['api-key'], 'secret-unit-test-key')
            self.assertNotIn('authorization', request.headers)
            return httpx.Response(200, json=completion(choices=[{'finish_reason': 'stop',
                                   'message': {'content': '{"ok":true}'}}]))
        with self.transport(handler):
            text, status = await self.call(config=config, request=self.request.model_copy(update={'expected_format': 'json'}))
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(text), {'ok': True})

    async def test_timeout_no_retry_and_reservation_is_kept(self):
        calls = []
        def handler(request):
            calls.append(request)
            raise httpx.ReadTimeout('secret provider details')
        with self.transport(handler):
            self.assertEqual((await self.call())[1], 504)
        self.assertEqual(len(calls), 1)
        self.assertTrue(self.result['execution']['outcome_unknown'])
        self.assertNotIn('secret provider details', json.dumps(self.result))
        # Same operation cannot be billed/sent a second time after uncertainty.
        result = route(self.request, self.catalogue)
        result['id'] = self.result['id']
        with patch('external.httpx.AsyncClient') as client:
            self.assertEqual((await self.call(result=result))[1], 409)
            client.assert_not_called()

    async def test_errors_redirects_and_invalid_json_never_trigger_fallback(self):
        for status, payload in ((401, {'error': 'private details'}), (429, {}), (503, {}),
                                (302, {}), (200, {'choices': []})):
            result = route(self.request, self.catalogue)
            calls = []
            def handler(request):
                calls.append(request)
                return httpx.Response(status, json=payload, headers={'Location': 'https://other.invalid/'})
            with self.transport(handler):
                self.assertEqual((await self.call(result=result))[1], 502)
            self.assertLessEqual(len(calls), 1)
            self.assertIsNone(result['selected'])
            # Separate period for each intentionally independent test scenario.
            self.config = self.config.model_copy(update={'budget_period': self.config.budget_period+'x'})

    async def test_insufficient_budget_and_unsupported_format_no_http(self):
        for config, request in (
            (self.config.model_copy(update={'budget_eur': Decimal('.000001')}), self.request),
            (self.config, self.request.model_copy(update={'max_cost': .000001})),
            (self.config.model_copy(update={'providers': [self.config.providers[0].model_copy(update={'json_mode': False})]}),
             self.request.model_copy(update={'expected_format': 'json'}))):
            with patch('external.httpx.AsyncClient') as client:
                self.assertEqual((await self.call(config=config, request=request))[1], 409)
                client.assert_not_called()


class ExternalApiTests(unittest.TestCase):
    def test_http_dispatch_is_wired_and_history_contains_only_metadata(self):
        catalogue, config, request = fixtures()
        decision = route(request, catalogue)
        with tempfile.TemporaryDirectory() as directory, patch.object(app, 'DB_PATH', Path(directory)/'db.sqlite'), \
             patch.object(app, 'REMOTE_LEDGER', Path(directory)/'budget.sqlite'), \
             patch.object(app, 'EXTERNAL', config), patch.object(app, 'CATALOGUE', catalogue), \
             patch.object(app, 'route', side_effect=lambda _: deepcopy(decision)), \
             patch.dict(os.environ, {'TFM_TEST_EXTERNAL_KEY': 'secret-unit-test-key'}):
            real_client = httpx.AsyncClient
            with patch('external.httpx.AsyncClient', side_effect=lambda **kwargs:
                       real_client(transport=httpx.MockTransport(lambda _: httpx.Response(200, json=completion())), **kwargs)):
                with TestClient(app.app) as client:
                    token = client.get('/api/config').json()['token']
                    response = client.post('/api/execute', json=request.model_dump(), headers={'x-session-token': token})
                    self.assertEqual(response.status_code, 200)
                    history = json.dumps(client.get('/api/history').json())
                    self.assertNotIn('External fictional answer', history)
                    self.assertNotIn('secret-unit-test-key', history)


if __name__ == '__main__':
    unittest.main()
