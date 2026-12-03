import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from router import RouteRequest
import app
from runtime_privacy import inspect,apply,VERSION


class RuntimePrivacyTests(unittest.TestCase):
 def test_new_sensitive_classes_raise_public_to_sensitive(self):
  for prompt in ['Caso ficticio: Ana tiene VIH.','Caso ficticio: Luis pertenece al sindicato Ejemplo.',
                 'Pasaporte ficticio AB1234567.','Authorization: Bearer DEMO_TEST_ONLY','DNI 12 345 678 Z']:
   r,e=apply(RouteRequest(prompt=prompt,privacy='public',allow_remote=True));self.assertEqual(r.privacy,'sensitive');self.assertTrue(e['local_only'])
 def test_normalization_is_inspection_only(self):
  prompt='Correo ana＠example．org';r,e=apply(RouteRequest(prompt=prompt,privacy='public',allow_remote=True));self.assertEqual(r.prompt,prompt);self.assertEqual(r.privacy,'sensitive')
 def test_explicit_restrictions_and_no_optin_never_relaxed(self):
  for label,opt in [('internal',True),('sensitive',True),('public',False)]:
   r,e=apply(RouteRequest(prompt='Texto abstracto.',privacy=label,allow_remote=opt));self.assertEqual(r.privacy,label);self.assertTrue(e['local_only']);self.assertEqual(r.allow_remote,opt)
 def test_public_safe_control_remains_admissible(self):
  self.assertFalse(inspect('Escribe un poema sobre el viento.','public',True)['local_only'])
 def test_trace_has_rule_counts_without_identifiers(self):
  r=inspect('nuevo@example.org','public',True);self.assertNotIn('example.org',json.dumps(r));self.assertEqual(r['version'],VERSION);self.assertIsNone(r['confidence'])
 def test_historical_v3_detector_is_not_monkeypatched(self):
  from privacy import inspect_privacy
  self.assertFalse(inspect_privacy('Caso ficticio: Luis pertenece al sindicato Ejemplo.','public',True)['sensitive_signal'])
 def test_api_direct_blocks_before_provider_credentials(self):
  with tempfile.TemporaryDirectory() as d,patch.object(app,'DB_PATH',Path(d)/'app.sqlite'),patch('direct.remote_profile') as credentials:
   # Direct call bypasses HTTP auth only, not request guards or dispatcher logic.
   import asyncio
   from direct import DirectRequest
   response=asyncio.run(app.direct_execution(DirectRequest(destination_id='mistral-paid',request=RouteRequest(prompt='Caso ficticio: Ana tiene VIH.',privacy='public',allow_remote=True))))
   self.assertEqual(response.status_code,409);credentials.assert_not_called()
   raw=json.loads(response.body);self.assertTrue(raw['decision']['runtime_privacy']['local_only'])
 def test_api_router_records_effective_and_declared_privacy(self):
  import asyncio
  result,effective=asyncio.run(app.prepare_decision(RouteRequest(prompt='Caso ficticio: Ana tiene VIH.',privacy='public',allow_remote=True)))
  self.assertEqual(effective.privacy,'sensitive');self.assertEqual(result['runtime_privacy']['declared_privacy'],'public');self.assertTrue(result['analysis']['local_only'])
 def test_api_agent_receives_restricted_request_before_model(self):
  import asyncio
  from agent_workflow import WorkflowRequest
  async def workflow(body,*a,**kw):
   self.assertEqual(body.request.privacy,'sensitive')
   return {'id':'fiction','workflow':{'status':'abstained'},'runtime_privacy':{}},None,409
  with tempfile.TemporaryDirectory() as d,patch.object(app,'DB_PATH',Path(d)/'app.sqlite'),patch.object(app,'run_workflow',side_effect=workflow):
   response=asyncio.run(app.agent_workflow(WorkflowRequest(request=RouteRequest(prompt='Caso ficticio: Ana tiene VIH.',privacy='public',allow_remote=True))))
   self.assertEqual(response.status_code,409)
 def test_safe_public_http_path_reaches_intercepted_credential_gate(self):
  class ObservedGate(Exception):pass
  with tempfile.TemporaryDirectory() as d,patch.object(app,'DB_PATH',Path(d)/'app.sqlite'),patch('direct.remote_profile',side_effect=ObservedGate):
   with TestClient(app.app) as client:
    with self.assertRaises(ObservedGate):client.post('/api/direct/execute',headers={'x-session-token':app.TOKEN},json={'destination_id':'groq-free','request':{'prompt':'Escribe un poema sobre el viento.','privacy':'public','allow_remote':True}})
