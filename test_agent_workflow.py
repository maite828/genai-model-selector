"""Coordinator uses tools, obeys evidence gates and never repeats side effects."""
import asyncio
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient

import app
from agent import AgentPolicy
from agent_workflow import WorkflowRequest, CoordinatorPolicy, routing_snapshot, select_authorized, run_workflow
from catalogue import CATALOGUE
from external import load_external
from router import RouteRequest


def call(name,**args):return {'function':{'name':name,'arguments':args or {'scope':'current'}}}
def reply(*calls):return {'done':True,'done_reason':'stop','prompt_eval_count':100,'eval_count':20,
    'message':{'role':'assistant','content':'private model text','tool_calls':list(calls)}}
def inventory():
 return [{'id':'ollama:'+m,'provider':'Ollama','model':m,'location':'local','ready':True,'blockers':[]}
         for m in ['llama3.2:latest','qwen2.5:latest','qwen3:8b','gemma3:latest','mistral:latest','llama3.1:latest']]+[
         {'id':p,'provider':p,'model':'remote-test-model','location':'remote','ready':True,'blockers':[]} for p in ['groq-free','mistral-paid']]
BINDINGS={'local-small':'llama3.2:latest','local-large':'qwen2.5:latest'}
ACTIVE=load_external('config/external.json')


class SnapshotTests(unittest.TestCase):
 def test_all_eight_visible_but_no_fabricated_quality_or_shared_remote_metrics(self):
  with patch('agent_workflow.remote_profile',side_effect=ValueError):
   snap,gates,ids=routing_snapshot(CATALOGUE,inventory(),BINDINGS,'demonstration')
  self.assertEqual(len(snap.models),8)
  for m in snap.models:
   if m.id not in ['ollama:llama3.2:latest','ollama:qwen2.5:latest']:
    self.assertTrue(all(v is None for v in m.quality.values()))
  r=select_authorized(RouteRequest(prompt='Fictional request'),snap,gates)
  self.assertEqual(r['selected']['id'],'ollama:llama3.2:latest')
  self.assertTrue(all(c['score'] is None for c in r['candidates'] if not c['eligible']))

 def test_strict_default_abstains_instead_of_promoting_demo_to_empirical(self):
  with patch('agent_workflow.remote_profile',side_effect=ValueError):snap,gates,_=routing_snapshot(CATALOGUE,inventory(),BINDINGS,'empirical')
  r=select_authorized(RouteRequest(prompt='Fictional request'),snap,gates)
  self.assertIsNone(r['selected']);self.assertTrue(all(v is None for m in snap.models for v in m.quality.values()))

 def test_empty_inventory_explicitly_abstains(self):
  snap,gates,_=routing_snapshot(CATALOGUE,[],BINDINGS,'demonstration')
  self.assertIsNone(select_authorized(RouteRequest(prompt='x'),snap,gates)['selected'])


class CoordinatorTests(unittest.IsolatedAsyncioTestCase):
 def transport(self,replies,cloud=False):
  queue=iter(replies)
  def handle(request):
   self.assertEqual(request.url.host,'127.0.0.1')
   if request.url.path=='/api/tags':data={'models':[{'name':'qwen2.5:latest','digest':'test-digest',**({'remote_host':'example.invalid'} if cloud else {})}]}
   elif request.url.path=='/api/show':data={'capabilities':['completion','tools']}
   else:data=next(queue)
   return httpx.Response(200,json=data)
  return httpx.MockTransport(handle)

 async def run_case(self,replies,*,mode='demonstration',execute=True,executor=None,policy=None,analysis_status='completed',cloud=False,progress=None):
  req=RouteRequest(prompt='WRITE_PRIVATE_TOKEN',privacy='internal',analysis_mode='agent')
  analysis={'status':analysis_status,'reason':'missing_requirements' if analysis_status!='completed' else None}
  with patch('agent_workflow.analyze_with_agent',new=AsyncMock(return_value=(req,analysis,'missing_requirements' if analysis_status!='completed' else None))),patch('agent_workflow.execute_direct',new=executor or AsyncMock(return_value=({'execution':{'status':'completed','model':'llama3.2:latest'}},'PRIVATE GENERATED TEXT',200))) as send,patch('agent_workflow.remote_profile',side_effect=ValueError):
   result=await run_workflow(WorkflowRequest(request=req,evidence_mode=mode,execute=execute),ACTIVE,BINDINGS,'unused',
       transport=self.transport(replies,cloud),inventory=inventory(),policy=policy,progress=progress)
   return result,send

 async def test_real_tool_control_with_two_roles_and_verified_generation(self):
  (record,text,status),send=await self.run_case([reply(call('analyze_request'),call('inspect_candidates')),
      reply(call('rank_candidates'),call('execute_selection'),call('verify_result'))])
  self.assertEqual((text,status),('PRIVATE GENERATED TEXT',200));self.assertEqual(record['workflow']['status'],'completed')
  self.assertEqual(record['workflow']['steps'][1]['tools'],['rank_candidates','execute_selection','verify_result'])
  self.assertEqual(send.await_count,1)
  body=send.await_args.args[0];self.assertEqual(body.destination_id,'ollama:llama3.2:latest')
  self.assertEqual(body.request.privacy,'internal');self.assertNotIn('WRITE_PRIVATE_TOKEN',json.dumps(record));self.assertNotIn('PRIVATE GENERATED TEXT',json.dumps(record));self.assertNotIn('private model text',json.dumps(record))
  self.assertFalse(record['workflow']['semantic_quality_verified'])

 async def test_progress_follows_actual_actions_and_never_exposes_user_content(self):
  stages=[]
  (record,_,_),send=await self.run_case([reply(call('analyze_request'),call('inspect_candidates'),call('rank_candidates'),call('execute_selection'),call('verify_result'))],progress=stages.append)
  self.assertEqual(stages,['planning','analyzing','selecting','generating','verifying','completed'])
  self.assertNotIn('WRITE_PRIVATE_TOKEN',json.dumps(stages));self.assertEqual(send.await_count,1)

 async def test_empirical_gate_stops_before_generator(self):
  (record,text,status),send=await self.run_case([reply(call('analyze_request'),call('inspect_candidates'),call('rank_candidates'))],mode='empirical')
  self.assertEqual(record['workflow']['status'],'abstained');self.assertIsNone(record['selected']);send.assert_not_awaited()

 async def test_clarification_stops_all_ranking_and_generation(self):
  (record,_,_),send=await self.run_case([reply(call('analyze_request'))],analysis_status='needs_clarification')
  self.assertEqual(record['workflow']['status'],'needs_clarification');send.assert_not_awaited()

 async def test_invalid_args_or_premature_finish_never_execute(self):
  for calls in [[call('execute_selection')],[call('finish',status='completed')],
      [call('analyze_request'),call('execute_selection',scope='current',max_cost=100)],
      [call('finish',status='failed'),call('execute_selection')]]:
   (record,_,status),send=await self.run_case([reply(*calls)])
   self.assertEqual(status,409);self.assertEqual(record['workflow']['status'],'failed');send.assert_not_awaited()

 async def test_no_execution_when_preview_requested(self):
  (record,text,status),send=await self.run_case([reply(call('analyze_request'),call('inspect_candidates'),call('rank_candidates')),
      reply(call('finish',status='selected'))],execute=False)
  self.assertEqual(record['workflow']['status'],'selected');send.assert_not_awaited()

 async def test_failed_or_unknown_generator_is_never_retried(self):
  send=AsyncMock(return_value=({'execution':{'status':'failed','reason':'timeout','outcome_unknown':True}},None,504))
  (record,_,_),send=await self.run_case([reply(call('analyze_request'),call('inspect_candidates'),call('rank_candidates'),call('execute_selection'))],executor=send)
  self.assertEqual(record['workflow']['status'],'failed');self.assertTrue(record['execution']['outcome_unknown']);self.assertEqual(send.await_count,1)

 async def test_cloud_coordinator_cannot_receive_prompt(self):
  (record,_,_),send=await self.run_case([],cloud=True)
  self.assertEqual(record['workflow']['reason'],'installed_local_coordinator_required');send.assert_not_awaited()

 async def test_outer_deadline_preserves_unknown_execution(self):
  async def slow(*args):await asyncio.sleep(.2)
  send=AsyncMock(side_effect=slow)
  (record,_,_),send=await self.run_case([reply(call('analyze_request'),call('inspect_candidates'),call('rank_candidates'),call('execute_selection'))],executor=send,policy=CoordinatorPolicy(timeout_seconds=.02))
  self.assertEqual(record['workflow']['reason'],'coordinator_timeout');self.assertTrue(record['execution']['outcome_unknown']);self.assertEqual(send.await_count,1)


class WorkflowApiTests(unittest.TestCase):
 def test_persistent_run_id_rejects_replay_and_keeps_prompt_out_of_history(self):
  payload={'request':{'prompt':'PRIVATE_123'},'run_id':'dbe8a744-559d-4089-adc9-52ac0063d49e'}
  record={'id':'synthetic-run','workflow':{'status':'completed'}}
  with tempfile.TemporaryDirectory() as d,patch.object(app,'DB_PATH',Path(d)/'db.sqlite'),patch.object(app,'run_workflow',new=AsyncMock(return_value=(record,'test answer',200))) as run:
   client=TestClient(app.app);headers={'X-Session-Token':app.TOKEN}
   self.assertEqual(client.post('/api/agent/run',json=payload).status_code,403)
   self.assertEqual(client.post('/api/agent/run',json=payload,headers=headers).status_code,200)
   client=TestClient(app.app)
   self.assertEqual(client.post('/api/agent/run',json=payload,headers=headers).status_code,409);self.assertEqual(run.await_count,1)
   self.assertNotIn('PRIVATE_123',json.dumps(client.get('/api/history').json()))

class WorkflowProgressApiTests(unittest.TestCase):
 def test_progress_returns_only_status_and_rejects_non_uuid(self):
  from uuid import uuid4
  identifier=str(uuid4())
  with tempfile.TemporaryDirectory() as d,patch.object(app,'DB_PATH',Path(d)/'db.sqlite'):
   client=TestClient(app.app)
   self.assertEqual(client.get('/api/agent/progress/'+identifier).json(),{'status':'not_found'})
   with app.database() as conn:
    conn.execute('CREATE TABLE workflow_runs (id TEXT PRIMARY KEY,status TEXT,decision_id TEXT)')
    conn.execute('INSERT INTO workflow_runs VALUES (?,?,?)',(identifier,'generating','private-decision-id'))
   self.assertEqual(client.get('/api/agent/progress/'+identifier).json(),{'status':'generating'})
   self.assertEqual(client.get('/api/agent/progress/not-a-uuid').status_code,422)
