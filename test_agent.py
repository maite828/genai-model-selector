import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import httpx
from fastapi.testclient import TestClient
import app
from agent import AgentPolicy, agent_route
from router import RouteRequest


def call(name,args=None):return {'function':{'name':name,'arguments':({'scope':'current'} if args is None and name.startswith('inspect_') else args or {})}}
def completion(*calls,done_reason='stop'):
    return {'model':'qwen2.5:latest','done':True,'done_reason':done_reason,
            'prompt_eval_count':100,'eval_count':20,
            'message':{'role':'assistant','content':'PRIVATE INTERNAL TEXT NEVER PERSIST','tool_calls':list(calls)}}


class AgentTests(unittest.IsolatedAsyncioTestCase):
    def transport(self,responses,*,cloud=False,tools=True):
        self.paths=[];queue=iter(responses)
        def handle(request):
            self.assertEqual(request.url.host,'127.0.0.1')
            self.paths.append(request.url.path)
            if request.url.path=='/api/tags':data={'models':[{'name':'qwen2.5:latest','digest':'frozen-digest',**({'remote_host':'cloud.invalid'} if cloud else {})}]}
            elif request.url.path=='/api/show':data={'capabilities':['completion','tools'] if tools else ['completion']}
            else:data=next(queue)
            return httpx.Response(200,json=data)
        return httpx.MockTransport(handle)

    def request(self,**kwargs):return RouteRequest(prompt='Escribe una función de Python sin revelar ANA_PRIVATE_123',analysis_mode='agent',privacy='public',allow_remote=True,**kwargs)

    async def test_dynamic_tool_sequences_and_automatic_task(self):
        transport=self.transport([completion(call('inspect_catalogue'),call('inspect_request')),
             completion(call('submit_analysis',{'task':'code','sensitive':False,'certainty':'clear'}))])
        result,effective=await agent_route(self.request(task_mode='automatic'),task_mode='automatic',transport=transport)
        self.assertEqual(effective.task,'code');self.assertEqual(result['analysis']['task_source'],'agent')
        self.assertEqual(result['agent']['status'],'completed')
        self.assertEqual(result['agent']['steps'][0]['tools'],['inspect_catalogue','inspect_request'])
        self.assertIsNotNone(result['agent']['latency_ms'])
        self.assertNotIn('ANA_PRIVATE',json.dumps(result));self.assertNotIn('PRIVATE INTERNAL',json.dumps(result))

    async def test_agent_cannot_relax_privacy_budget_or_declared_task(self):
        transport=self.transport([completion(call('inspect_request')),
             completion(call('submit_analysis',{'task':'code','sensitive':False,'certainty':'clear'}))])
        request=RouteRequest(
            prompt='ana@example.org',analysis_mode='agent',task='summary',privacy='sensitive',allow_remote=True,max_cost=0)
        result,effective=await agent_route(request,transport=transport)
        self.assertEqual(effective.task,'summary');self.assertEqual(effective.privacy,'sensitive')
        self.assertTrue(result['analysis']['local_only']);self.assertIsNone(result['selected'])
        self.assertFalse(next(c for c in result['candidates'] if c['location']=='remote')['eligible'])
        self.assertNotIn('ana@example.org',json.dumps(result))

    async def test_agent_may_only_tighten_privacy(self):
        transport=self.transport([completion(call('inspect_request')),completion(call('submit_analysis',{'task':'writing','sensitive':True,'certainty':'clear'}))])
        result,effective=await agent_route(self.request(),transport=transport)
        self.assertEqual(effective.privacy,'sensitive');self.assertTrue(result['agent']['privacy_tightened'])
        self.assertTrue(result['analysis']['local_only'])

    async def test_clarification_and_uncertain_analysis_never_select_or_execute(self):
        for terminal in [call('request_clarification',{'reason':'missing_requirements'}),
                         call('submit_analysis',{'task':'summary','sensitive':False,'certainty':'uncertain'})]:
            transport=self.transport([completion(call('inspect_request')),completion(terminal)])
            result,_=await agent_route(self.request(),transport=transport)
            self.assertEqual(result['agent']['status'],'needs_clarification')
            self.assertIsNone(result['selected']);self.assertIsNotNone(result['clarification'])
            self.assertIsNone(result['execution'])

    async def test_unknown_tools_extraneous_args_and_uninspected_proposal_fail_closed(self):
        for bad in [call('read_file',{'path':'secret'}),call('inspect_models',{'endpoint':'https://evil.invalid'}),
                    call('submit_analysis',{'task':'code','sensitive':False,'certainty':'clear'}),
                    call('request_clarification',{'reason':'missing_requirements','prompt':'leak'})]:
            result,_=await agent_route(self.request(),transport=self.transport([completion(bad)]))
            self.assertEqual(result['agent']['status'],'failed');self.assertIsNone(result['selected'])
            self.assertNotIn('secret',json.dumps(result));self.assertNotIn('evil.invalid',json.dumps(result))

    async def test_model_alias_and_capability_block_before_chat(self):
        for opts in [{'cloud':True},{'tools':False}]:
            result,_=await agent_route(self.request(),transport=self.transport([],**opts))
            self.assertEqual(result['agent']['status'],'failed');self.assertNotIn('/api/chat',self.paths)

    async def test_truncation_and_turn_budget(self):
        for responses,policy in [([completion(call('inspect_request'),done_reason='length')],AgentPolicy()),
            ([completion(call('inspect_request'))],AgentPolicy(max_steps=1))]:
            result,_=await agent_route(self.request(),policy=policy,transport=self.transport(responses))
            self.assertEqual(result['agent']['status'],'failed');self.assertIsNone(result['selected'])

    async def test_missing_source_cannot_be_certified_clear_by_model(self):
        req=RouteRequest(prompt='Resume el documento.',analysis_mode='agent')
        result,_=await agent_route(req,transport=self.transport([completion(call('inspect_request')),completion(call('submit_analysis',{'task':'summary','sensitive':False,'certainty':'clear'}))]))
        self.assertEqual(result['agent']['status'],'needs_clarification')
        self.assertEqual(result['agent']['disposition_source'],'deterministic_input_guard')
        self.assertEqual(result['clarification']['reason'],'missing_requirements')
        self.assertIsNone(result['selected'])

    async def test_tool_budget_and_terminal_order(self):
        responses=[completion(call('inspect_request'),call('inspect_catalogue'))]
        result,_=await agent_route(self.request(),policy=AgentPolicy(max_tool_calls=1),transport=self.transport(responses))
        self.assertEqual(result['agent']['reason'],'tool_limit')
        result,_=await agent_route(self.request(),transport=self.transport([completion(
            call('request_clarification',{'reason':'ambiguous_task'}),call('inspect_models'))]))
        self.assertEqual(result['agent']['reason'],'tool_after_terminal')

    async def test_deadline_and_oversized_context(self):
        async def slow(request):
            import asyncio
            await asyncio.sleep(.2)
            return httpx.Response(200,json={})
        result,_=await agent_route(self.request(),policy=AgentPolicy(timeout_seconds=.01),transport=httpx.MockTransport(slow))
        self.assertEqual(result['agent']['reason'],'agent_timeout')
        request=RouteRequest(prompt='x'*10000,analysis_mode='agent')
        result,_=await agent_route(request,transport=self.transport([]))
        self.assertEqual(result['agent']['reason'],'agent_context_limit');self.assertNotIn('/api/chat',self.paths)


class AgentApiTests(unittest.TestCase):
    def test_failed_agent_never_invokes_generation_and_returns_trace(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(app,'DB_PATH',Path(folder)/'test.sqlite'), TestClient(app.app) as client:
            headers={'x-session-token':client.get('/api/config').json()['token']}
            result={'id':'test','status':'abstained','selected':None,'agent':{'status':'failed'},'execution':None}
            from unittest.mock import AsyncMock
            with patch.object(app,'agent_route',AsyncMock(return_value=(result,RouteRequest(prompt='x')))) as agent, patch.object(app,'execute_local') as execute:
                res=client.post('/api/execute',json={'prompt':'x','analysis_mode':'agent','task_mode':'automatic'},headers=headers)
                self.assertEqual(res.status_code,409);execute.assert_not_called()
                self.assertEqual(agent.await_args.kwargs['task_mode'],'automatic')
                self.assertEqual(res.json()['decision']['agent']['status'],'failed')
            self.assertEqual(client.post('/api/route',json={'prompt':'x','task_mode':'automatic'},headers=headers).status_code,422)
