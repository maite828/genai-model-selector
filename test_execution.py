import asyncio
import json
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
from execution import ExecutionPolicy, InvalidOutput, execute_local, validate_output
from router import RouteRequest, route


def response(data,status=200):
    return httpx.Response(status,json=data,request=httpx.Request('POST','http://127.0.0.1:11434/test'))


class OutputTests(unittest.TestCase):
    def test_invalid_outputs(self):
        for data in [None,{}, {'done':False,'response':'x'},
            {'done':True,'done_reason':'length','response':'x'},
            {'done':True,'done_reason':'stop','response':'   '}]:
            with self.assertRaises(InvalidOutput): validate_output(data,'text')

    def test_strict_json(self):
        for text in ['```json\n{}\n```','NaN','{"x":NaN}','{"nested":[1e999]}','{"x":1,"x":2}','[]','{"a":1} extra']:
            with self.assertRaises(InvalidOutput): validate_output({'done':True,'done_reason':'stop','response':text},'json')
        self.assertEqual(validate_output({'done':True,'done_reason':'stop','response':'{"ok":true}'},'json'),'{"ok":true}')


class ExecutionTests(unittest.IsolatedAsyncioTestCase):
    def request(self,**kwargs): return RouteRequest(prompt='Private test input',profile='cost',**kwargs)

    def client(self,outputs):
        client=MagicMock()
        client.get=AsyncMock(return_value=response({'models':[{'name':'small','digest':'s'},{'name':'large','digest':'l'}]}))
        queue=iter(outputs)
        async def post(url,**kwargs):
            if url.endswith('/api/show'): return response({})
            item=next(queue)
            if isinstance(item,Exception): raise item
            return item
        client.post=AsyncMock(side_effect=post)
        context=MagicMock();context.__aenter__=AsyncMock(return_value=client);context.__aexit__=AsyncMock(return_value=False)
        return client,context

    async def test_truncated_response_falls_back_without_relaxing_policy(self):
        request=self.request(privacy='sensitive',allow_remote=True)
        result=route(request)
        client,context=self.client([response({'done':True,'done_reason':'length','response':'bad'}),response({'done':True,'done_reason':'stop','response':'Good output'})])
        with patch('execution.httpx.AsyncClient',return_value=context):
            text,status=await execute_local(result,request,{'local-small':'small','local-large':'large'},'http://127.0.0.1:11434',ExecutionPolicy())
        self.assertEqual((text,status),('Good output',200))
        self.assertEqual(result['selected']['id'],'local-large')
        self.assertTrue(result['execution']['fallback_used'])
        self.assertEqual([a['status'] for a in result['execution']['attempts']],['invalid','completed'])
        self.assertFalse(result['candidates'][2]['eligible'])
        self.assertNotIn(request.prompt,json.dumps(result))
        self.assertNotIn('Good output',json.dumps(result))

    async def test_unconfigured_and_remote_never_open_client(self):
        request=self.request()
        with patch('execution.httpx.AsyncClient') as client:
            result=route(request)
            text,status=await execute_local(result,request,{},'http://127.0.0.1:11434',ExecutionPolicy())
            self.assertEqual(status,409);client.assert_not_called()

    async def test_retry_is_bounded_and_falls_back(self):
        request=self.request();result=route(request)
        client,context=self.client([response({},503),response({},503),response({'done':True,'done_reason':'stop','response':'ok'})])
        with patch('execution.httpx.AsyncClient',return_value=context):
            text,status=await execute_local(result,request,{'local-small':'small','local-large':'large'},'http://127.0.0.1:11434',ExecutionPolicy(retry_delay_seconds=0))
        self.assertEqual(status,200)
        self.assertEqual([a['candidate_id'] for a in result['execution']['attempts']],['local-small','local-small','local-large'])

    async def test_http_timeout_stops_without_duplicate_generation(self):
        request=self.request();result=route(request)
        client,context=self.client([httpx.ReadTimeout('private provider message')])
        with patch('execution.httpx.AsyncClient',return_value=context):
            text,status=await execute_local(result,request,{'local-small':'small','local-large':'large'},'http://127.0.0.1:11434',ExecutionPolicy())
        self.assertEqual(status,504)
        self.assertEqual(len(result['execution']['attempts']),1)
        self.assertTrue(result['execution']['outcome_unknown'])
        self.assertIsNone(result['selected'])
        self.assertNotIn('private provider message',json.dumps(result))

    async def test_total_deadline_cancels_pending_call(self):
        request=self.request();result=route(request)
        client,context=self.client([])
        async def slow(*args,**kwargs): await asyncio.sleep(10)
        client.get.side_effect=slow
        with patch('execution.httpx.AsyncClient',return_value=context):
            text,status=await execute_local(result,request,{'local-small':'small'},'http://127.0.0.1:11434',ExecutionPolicy(total_timeout_seconds=.02))
        self.assertEqual(status,504)
        self.assertEqual(result['execution']['reason'],'total_timeout')
        self.assertEqual(result['execution']['attempts'][0]['status'],'failed')
        context.__aexit__.assert_awaited_once()

    async def test_all_invalid_outputs_abstain(self):
        request=self.request();result=route(request)
        client,context=self.client([response({'done':True,'done_reason':'stop','response':''}),response({'done':True,'done_reason':'stop','response':''})])
        with patch('execution.httpx.AsyncClient',return_value=context):
            text,status=await execute_local(result,request,{'local-small':'small','local-large':'large'},'http://127.0.0.1:11434',ExecutionPolicy())
        self.assertEqual(status,502);self.assertIsNone(text)
        self.assertEqual(result['status'],'abstained')
        self.assertIsNone(result['selected'])


if __name__=='__main__': unittest.main()
