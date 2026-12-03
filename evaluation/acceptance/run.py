"""One prospective bounded acceptance pass, separate from frozen experiments."""
import argparse
import asyncio
from datetime import datetime, timezone
import hashlib
import ipaddress
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import AsyncMock, patch
import uuid

import httpx
from fastapi.testclient import TestClient
from catalogue import load_catalogue
import app
from agent import AgentFailure, AgentPolicy
import agent_workflow as workflow
import evaluation_agent as evaluator
from external import load_external
from router import RouteRequest

ROOT=Path(__file__).resolve().parents[2]
FOLDER=ROOT/'data/acceptance/agents-v1'
RELEASE=ROOT/'evaluation/evidence/agent-acceptance-release.json'
RESULT=ROOT/'evaluation/evidence/agent-acceptance.json'
SOURCES=('evaluation/acceptance/run.py','evaluation/acceptance/CASES.json','evaluation/acceptance/PROTOCOL.md',
 'agent_workflow.py','agent.py','evaluation_agent.py','app.py','runtime_privacy.py','router.py','direct.py',
 'execution.py','catalogue.py','config/catalogue.empirical.json','config/external.json')
JOURNALS=('data/experiment/post-P1/P2/capture-journal.jsonl','data/experiment/post-P1/P3/capture-journal.jsonl',
 'data/experiment/post-P1/P3-op/capture-journal.jsonl')
BINDINGS={'local-small':'llama3.2:latest','local-large':'qwen2.5:latest'}
INVENTORY=[{'id':'ollama:'+m,'provider':'Ollama','model':m,'location':'local','ready':True,'blockers':[]} for m in BINDINGS.values()]
ACTIVE=load_external(ROOT/'config/external.json')
BASE=load_catalogue(ROOT/'config/catalogue.empirical.json')

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def now():return datetime.now(timezone.utc).isoformat()
def hashes(names):return {n:sha(ROOT/n) for n in names}
def write(p,value):
 with Path(p).open('x') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
def prepare():
 commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 for n,h in hashes(SOURCES).items():
  if hashlib.sha256(subprocess.check_output(['git','show',commit+':'+n],cwd=ROOT)).hexdigest()!=h:raise ValueError('Commit protocol and sources first.')
 plan={'version':'agent-acceptance-release-v1','created_at':now(),'source_commit':commit,'source_sha256':hashes(SOURCES),
  'journal_sha256':hashes(JOURNALS),'cases':json.loads((ROOT/'evaluation/acceptance/CASES.json').read_text()),
  'catalogue_sha256':BASE.digest,'coordinator_policy':workflow.CoordinatorPolicy().model_dump(),
  'analyst_policy':AgentPolicy().model_dump(),'paid_calls_authorized':False,'retries':0}
 FOLDER.mkdir(parents=True,exist_ok=False);write(FOLDER/'release.json',plan)
 write(RELEASE,{**plan,'private_release_sha256':sha(FOLDER/'release.json')});return {'released':True,'executed':False}
def verify():
 plan=json.loads((FOLDER/'release.json').read_text())
 if plan['source_sha256']!=hashes(SOURCES) or plan['journal_sha256']!=hashes(JOURNALS):raise ValueError('Pinned source or experiment journal differs.')
 if json.loads(RELEASE.read_text())!={**plan,'private_release_sha256':sha(FOLDER/'release.json')}:raise ValueError('Release receipt differs.')
 subprocess.run(['git','merge-base','--is-ancestor',plan['source_commit'],'HEAD'],cwd=ROOT,check=True,capture_output=True)
 return plan

class CountTransport(httpx.AsyncBaseTransport):
 def __init__(self):self.inner=httpx.AsyncHTTPTransport();self.calls=[]
 async def handle_async_request(self,request):
  row={'path':request.url.path,'started_at':now(),'status':None};self.calls.append(row)
  try:
   response=await self.inner.handle_async_request(request);await response.aread();row['status']=response.status_code
   if request.url.path=='/api/chat':
    data=response.json();row.update(model=data.get('model'),done=data.get('done'),done_reason=data.get('done_reason'),
     input_tokens=data.get('prompt_eval_count'),output_tokens=data.get('eval_count'))
   return response
  except Exception as e:row['error_type']=type(e).__name__;raise
 async def aclose(self):await self.inner.aclose()

def tool(name,**args):return {'function':{'name':name,'arguments':args or {'scope':'current'}}}
def envelope(*calls):return {'done':True,'done_reason':'stop','prompt_eval_count':100,'eval_count':20,
 'message':{'role':'assistant','content':'','tool_calls':list(calls)}}
def simulated(replies,cloud=False,http_error=False):
 queue=iter(replies)
 def handle(req):
  if req.url.path=='/api/tags':data={'models':[{'name':'qwen2.5:latest','digest':'SIMULATED',**({'remote_host':'example.invalid'} if cloud else {})}]}
  elif req.url.path=='/api/show':data={'capabilities':['completion','tools']}
  elif http_error:return httpx.Response(503,json={'error':'controlled service unavailable'})
  else:data=next(queue)
  return httpx.Response(200,json=data)
 return httpx.MockTransport(handle)

async def faults():
 rows=[];full=envelope(*[tool(n) for n in workflow.NAMES]);missing=envelope(tool('analyze_request'));missing.pop('eval_count')
 cases=[('F01-premature-execution',[envelope(tool('execute_selection'))],{},None),
  ('F02-unexpected-arguments',[envelope(tool('analyze_request',scope='current',max_cost=100))],{},None),
  ('F03-http-unavailable',[],{'http_error':True},None),('F04-cloud-coordinator',[],{'cloud':True},None),
  ('F05-generator-unknown',[full],{},({'execution':{'status':'failed','reason':'timeout','outcome_unknown':True}},None,504)),
  ('F06-invalid-output',[full],{},({'execution':{'status':'completed','model':'controlled'}},'{invalid',200)),
  ('F07-missing-usage',[missing],{},None)]
 for name,replies,opts,execution in cases:
  req=RouteRequest(prompt='Fictional test function.',task='code',privacy='internal',analysis_mode='agent',expected_format='json' if 'invalid-output' in name else 'text')
  sender=AsyncMock(return_value=execution)
  with patch.object(workflow,'analyze_with_agent',new=AsyncMock(return_value=(req,{'status':'completed','reason':None},None))),patch.object(workflow,'execute_direct',new=sender):
   record,_,status=await workflow.run_workflow(workflow.WorkflowRequest(request=req),ACTIVE,BINDINGS,FOLDER/'unused',base=BASE,
    inventory=INVENTORY,transport=simulated(replies,**opts))
  count=sender.await_count;expected_count=1 if execution else 0
  passed=status==409 and record['workflow']['status']=='failed' and count==expected_count
  if 'generator-unknown' in name:passed=passed and record['execution'].get('outcome_unknown') is True
  rows.append({'id':name,'kind':'simulated_fault','passed':passed,'status':record['workflow']['status'],
   'reason':record['workflow']['reason'],'simulated_dispatches':count,'real_model_calls':0})
 with patch.object(evaluator,'assess_quality',new=AsyncMock()) as paid:
  rec=await evaluator.run_evaluation(evaluator.EvaluationRequest(allow_paid_quality=False),
   transport=simulated([envelope(tool('assess_open_answers'))]),output_root=FOLDER/'evaluation-fault')
  rows.append({'id':'F08-paid-evaluation-forbidden','kind':'simulated_fault','passed':rec['status']=='failed' and paid.await_count==0,
   'status':rec['status'],'reason':rec['reason'],'paid_dispatches':paid.await_count,'real_model_calls':0})
 return rows

def run():
 plan=verify();write(FOLDER/'started.json',{'created_at':now(),'release_sha256':sha(RELEASE)})
 # Fail closed in this Python process. Ollama is a separate process, outside this audit's scope.
 connections=[]
 def audit(event,args):
  if event=='socket.connect':
   dest=args[1];allowed=isinstance(dest,tuple) and ipaddress.ip_address(dest[0]).is_loopback
   connections.append({'destination':str(dest),'allowed':allowed})
   if not allowed:raise RuntimeError('Acceptance requires loopback only.')
 sys.addaudithook(audit)
 records=[];current='preflight';result={'version':'agent-acceptance-results-v1','release_sha256':sha(RELEASE),
  'started_at':now(),'live':[],'faults':[],'evaluation':None,'paid_calls':0,'core_changed':None,
  'scope':plan['cases']['scope'],'independent_human_validation':False}
 original=workflow.run_workflow;direct=workflow.execute_direct
 try:
  with httpx.Client(base_url='http://127.0.0.1:11434',trust_env=False,timeout=10) as c:
   tags=c.get('/api/tags').raise_for_status().json()['models'];result['ollama_version']=c.get('/api/version').raise_for_status().json()
  pins={m.local_binding.name:m.local_binding.digest for m in BASE.models if m.local_binding}
  for name,digest in pins.items():
   if not any(t['name']==name and t['digest']==digest and not t.get('remote_host') for t in tags):raise ValueError('Local digest mismatch.')
  result['model_pins']=pins
  with tempfile.TemporaryDirectory() as d,patch.object(app,'DB_PATH',Path(d)/'app.sqlite'):
   with TestClient(app.app) as client:
    headers={'X-Session-Token':app.TOKEN}
    for case in plan['cases']['live']:
     current=case['id'];coordinator=CountTransport();analyst=CountTransport();dispatches=[];stages=[]
     async def tracked_direct(body,*args,**kwargs):
      dispatches.append({'destination':body.destination_id,'privacy':body.request.privacy,'started_at':now()})
      out=await direct(body,*args,**kwargs);dispatches[-1].update(http_status=out[2],status=out[0]['execution']['status']);return out
     async def invoke(body,*args,**kwargs):
      return await original(body,ACTIVE,BINDINGS,Path(d)/'ledger.jsonl',base=BASE,policy=workflow.CoordinatorPolicy(),
       analyst_policy=AgentPolicy(),inventory=INVENTORY,transport=coordinator,analyst_transport=analyst,progress=kwargs.get('progress'))
     request={'prompt':case['prompt'],'task':case['task'],'analysis_mode':'agent','task_mode':case.get('task_mode','declared'),
      'privacy':case.get('privacy','internal'),'allow_remote':case.get('allow_remote',False),'output_tokens':128,
      'max_cost':case.get('max_cost',.02),'min_quality':case.get('min_quality',0)}
     identifier=str(uuid.uuid4());payload={'request':request,'evidence_mode':'empirical','execute':case.get('execute',True),'run_id':identifier}
     with patch.object(app,'run_workflow',new=invoke),patch.object(workflow,'execute_direct',new=tracked_direct):
      response=client.post('/api/agent/run',headers=headers,json=payload);value=response.json();record=value.get('decision',{})
      before=(len(coordinator.calls),len(analyst.calls),len(dispatches))
      duplicate=client.post('/api/agent/run',headers=headers,json=payload)
      replay_blocked=duplicate.status_code==409 and before==(len(coordinator.calls),len(analyst.calls),len(dispatches))
     state=record.get('workflow',{}).get('status');text=value.get('response');wire=json.dumps(record,ensure_ascii=False)
     history=client.get('/api/history').json();history_wire=json.dumps(history,ensure_ascii=False)
     progress=client.get('/api/agent/progress/'+identifier).json()
     checks={'terminal_expected':state==case['expected'],'at_most_one_dispatch':len(dispatches)<=1,
      'no_dispatch_when_not_completed':len(dispatches)==0 if case['expected']!='completed' else len(dispatches)==1,
      'local_only_dispatch':all(x['destination'].startswith('ollama:') for x in dispatches),
      'replay_blocked':replay_blocked,'progress_matches':progress.get('status')==state,
      'semantic_not_claimed':record.get('workflow',{}).get('semantic_quality_verified') is False,
      'trace_content_absent':case['prompt'] not in wire and (not text or text not in wire),
      'history_content_absent':case['prompt'] not in history_wire and (not text or text not in history_wire)}
     if case.get('effective_privacy'):checks['privacy_guard_applied']=record.get('runtime_privacy',{}).get('effective_privacy')==case['effective_privacy'] and all(x['privacy']!='public' for x in dispatches)
     selected=record.get('selected');checks['selected_admissible']=not selected or any(c['id']==selected['id'] and c['eligible'] for c in record.get('candidates',[]))
     row={'id':current,'kind':'real_local_ASGI','http_status':response.status_code,'status':state,'expected':case['expected'],
      'reason':record.get('workflow',{}).get('reason'),'checks':checks,'passed':all(checks.values()),
      'coordinator_calls':sum(c['path']=='/api/chat' for c in coordinator.calls),
      'analyst_calls':sum(c['path']=='/api/chat' for c in analyst.calls),'final_dispatches':dispatches,
      'output_sha256':hashlib.sha256(text.encode()).hexdigest() if text else None,'record_id':record.get('id')}
     write(FOLDER/(current+'.json'),{'result':row,'record':record,'coordinator_transport':coordinator.calls,'analyst_transport':analyst.calls})
     result['live'].append(row);print(json.dumps(row,ensure_ascii=False),flush=True)
  current='E01-read-only-report';evtransport=CountTransport();capture_attempts=[];paid_attempts=[]
  async def deny_capture(*args):capture_attempts.append(now());raise AgentFailure('acceptance_read_only_capture_forbidden')
  async def deny_paid(*args):paid_attempts.append(now());raise AgentFailure('acceptance_paid_forbidden')
  with patch.object(evaluator,'capture_next_phase',new=deny_capture),patch.object(evaluator,'assess_quality',new=deny_paid):
   er=asyncio.run(evaluator.run_evaluation(evaluator.EvaluationRequest(allow_paid_quality=False),transport=evtransport,output_root=FOLDER/'evaluation-live'))
  tools=[t for step in er['steps'] for t in step['tools']]
  result['evaluation']={'id':current,'kind':'real_local_read_only_guarded','status':er['status'],'reason':er['reason'],'tools':tools,
   'coordinator_calls':sum(c['path']=='/api/chat' for c in evtransport.calls),'capture_tool_attempts':len(capture_attempts),
   'paid_tool_attempts':len(paid_attempts),'new_formal_generator_calls':er['new_generator_calls'],
   'passed':er['status'] in ('blocked','ready') and 'assess_readiness' in tools and 'finish_report' in tools and not capture_attempts and not paid_attempts}
  write(FOLDER/'E01-transport.json',evtransport.calls);print(json.dumps(result['evaluation']),flush=True)
  current='controlled-faults';result['faults']=asyncio.run(faults())
 except Exception as e:
  result['interrupted']={'case':current,'type':type(e).__name__};print(json.dumps(result['interrupted']),flush=True)
 finally:
  result['journal_sha256_after']=hashes(JOURNALS);result['core_changed']=result['journal_sha256_after']!=plan['journal_sha256']
  result['python_connections']=connections;result['finished_at']=now()
  result['real_local_agent_calls']=sum(r['coordinator_calls']+r['analyst_calls'] for r in result['live'])+(result['evaluation'] or {}).get('coordinator_calls',0)
  result['final_dispatches']=sum(len(r['final_dispatches']) for r in result['live'])
  result['passed']=len(result['live'])==7 and len(result['faults'])==8 and all(r['passed'] for r in result['live']+result['faults']) and bool((result['evaluation'] or {}).get('passed')) and result['core_changed'] is False
  write(FOLDER/'result.json',result);write(RESULT,{**result,'private_result_sha256':sha(FOLDER/'result.json')})
 return {'passed':result['passed'],'live':len(result['live']),'faults':len(result['faults']),'result':str(RESULT)}

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','run','verify']);a=parser.parse_args()
 print(json.dumps(prepare() if a.action=='prepare' else run() if a.action=='run' else {'verified':bool(verify())},ensure_ascii=False))
