"""P1 evidence cannot silently migrate to different generators or measured costs."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
from catalogue import load_catalogue, effective_weights
from execution import execute_local, ExecutionPolicy
from operational_catalogue import ROOT, use_operational_catalogue
from router import RouteRequest, route
from agent_workflow import routing_snapshot, select_authorized

CAT = load_catalogue(ROOT / 'config/catalogue.empirical.json')
BINDINGS = {m.id: m.local_binding.name for m in CAT.models}


class OperationalTests(unittest.TestCase):
    def test_quality_matches_ledger_including_uncertainty(self):
        ledger = json.loads((ROOT / 'evaluation/evidence/p1-quality-ledger.json').read_text())
        for model, slot in zip(CAT.models, ('A', 'B'), strict=True):
            for task, value in model.quality.items():
                cell = ledger['models'][slot][task]
                self.assertEqual(value, cell['Q_IA_mean'])
                self.assertEqual(model.quality_samples[task], 20)
                self.assertEqual(model.quality_intervals[task], tuple(cell['declared_group_bootstrap_95'][k] for k in ('lower', 'upper')))
            self.assertIsNone(model.g_per_1k)
            self.assertEqual(model.evidence['cost'].kind, 'estimated')

    def test_explicit_balanced_fallback_and_quality_cost_tradeoff(self):
        self.assertEqual(effective_weights([.34, .33, .33], CAT), [.5, .5, 0])
        for profile, expected in [('quality', 'local-large'), ('cost', 'local-small'), ('balanced', 'local-small')]:
            result = route(RouteRequest(prompt='Fictional request', task='code', profile=profile), CAT)
            self.assertEqual(result['selected']['id'], expected)
            self.assertEqual(result['selected']['quality_samples'], 20)
            self.assertIsNone(result['selected']['emissions'])

    def test_budget_and_quality_threshold_can_abstain(self):
        for settings in [{'max_cost': 0}, {'task': 'reasoning', 'min_quality': .6}]:
            self.assertIsNone(route(RouteRequest(prompt='Fictional request', **settings), CAT)['selected'])

    def test_uncharacterized_destinations_remain_excluded_in_agent(self):
        inventory = [{'id': 'ollama:'+name, 'model': name, 'location': 'local', 'provider': 'Ollama', 'blockers': []}
                     for name in [*BINDINGS.values(), 'uncharacterized:latest']]
        snapshot, gates, _ = routing_snapshot(CAT, inventory, BINDINGS, 'empirical')
        result = select_authorized(RouteRequest(prompt='Fictional request', task='code'), snapshot, gates)
        self.assertEqual(snapshot.calibration, CAT.calibration)
        self.assertEqual(result['selected']['local_binding']['digest'], CAT.models[0].local_binding.digest)
        self.assertFalse(result['candidates'][-1]['eligible'])
        self.assertIsNone(result['candidates'][-1]['quality'])

    def test_launcher_uses_verified_public_catalogue(self):
        with patch.dict(os.environ, {}, clear=True):
            use_operational_catalogue()
            self.assertEqual(Path(os.environ['TFM_CATALOG_PATH']), ROOT/'config/catalogue.empirical.json')

    def test_launcher_rejects_tampered_catalogue(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'catalogue.json'
            data = CAT.model_dump(mode='json'); data['models'][0]['quality']['code'] = .99
            path.write_text(json.dumps(data))
            with patch.dict(os.environ, {}, clear=True), patch('operational_catalogue.CATALOGUE_PATH', path):
                with self.assertRaises(ValueError):
                    use_operational_catalogue()
                self.assertNotIn('TFM_CATALOG_PATH', os.environ)

    def test_explicit_catalogue_override_is_preserved(self):
        with patch.dict(os.environ, {'TFM_CATALOG_PATH': 'custom.json'}, clear=True):
            use_operational_catalogue()
            self.assertEqual(os.environ['TFM_CATALOG_PATH'], 'custom.json')


class GeneratorBindingTests(unittest.IsolatedAsyncioTestCase):
    async def test_agent_forwards_calibrated_identity_to_executor(self):
        from test_agent_workflow import CoordinatorTests, inventory, call, reply, ACTIVE
        from agent_workflow import run_workflow, WorkflowRequest
        request = RouteRequest(prompt='Fictional request', privacy='internal', task='code')
        send = AsyncMock(return_value=({'execution': {'status': 'completed', 'model': 'llama3.2:latest'}}, 'Example', 200))
        transport = CoordinatorTests().transport([reply(call('analyze_request'), call('inspect_candidates'),
            call('rank_candidates'), call('execute_selection'), call('verify_result'))])
        with patch('agent_workflow.analyze_with_agent', AsyncMock(return_value=(request, {'status': 'completed'}, None))), \
             patch('agent_workflow.execute_direct', send), patch('agent_workflow.remote_profile', side_effect=ValueError):
            result, _, status = await run_workflow(WorkflowRequest(request=request, evidence_mode='demonstration'),
                ACTIVE, BINDINGS, 'unused', base=CAT, transport=transport, inventory=inventory())
        self.assertEqual(status, 200)
        self.assertEqual(result['workflow']['evidence_mode'], 'empirical')
        self.assertEqual(send.await_args.kwargs['local_binding']['digest'], CAT.models[0].local_binding.digest)

    async def test_changed_digest_never_generates_or_retries(self):
        request = RouteRequest(prompt='Fictional request', profile='cost')
        result = route(request, CAT)
        client = MagicMock()
        client.get = AsyncMock(return_value=httpx.Response(200, json={'models': [
            {'name': name, 'digest': '0'*64} for name in BINDINGS.values()]},
            request=httpx.Request('GET', 'http://127.0.0.1/api/tags')))
        client.post = AsyncMock()
        context = MagicMock(); context.__aenter__ = AsyncMock(return_value=client); context.__aexit__ = AsyncMock(return_value=False)
        with patch('execution.httpx.AsyncClient', return_value=context):
            text, status = await execute_local(result, request, BINDINGS, 'http://127.0.0.1', ExecutionPolicy())
        self.assertEqual(status, 409); self.assertIsNone(text)
        self.assertEqual(result['execution']['reason'], 'model_profile_mismatch')
        self.assertEqual(len(result['execution']['attempts']), 2)
        client.post.assert_not_awaited()


if __name__ == '__main__':
    unittest.main()
