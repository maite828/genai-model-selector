"""Versioned repair verification. V1 failures remain immutable evidence."""
import argparse
import asyncio
import hashlib
import ipaddress
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
import uuid
import httpx
from fastapi.testclient import TestClient
from evaluation.acceptance import run as v1
import agent_workflow_runtime as runtime
import evaluation_agent as evaluator
import app
from agent import AgentPolicy

ROOT=v1.ROOT
FOLDER=ROOT/'data/acceptance/agents-v2'
RELEASE=ROOT/'evaluation/evidence/agent-acceptance-v2-release.json'
RESULT=ROOT/'evaluation/evidence/agent-acceptance-v2.json'
SOURCES=(*v1.SOURCES,'agent_workflow_runtime.py','test_agent_workflow_runtime.py','evaluation/acceptance/followup.py','evaluation/acceptance/FOLLOWUP.md')
CASES=[
 {'id':'B01-preview-regression','prompt':'Explica en una frase qué es una clave primaria de una tabla.','task':'knowledge','execute':False,'expected':'selected','kind':'regression'},
 {'id':'B02-missing-regression','prompt':'Resume el documento adjunto.','task':'summary','expected':'needs_clarification','kind':'regression'},
 {'id':'B03-new-preview','prompt':'Resume en una frase este texto: La biblioteca abre a las ocho y cierra a las seis.','task':'summary','execute':False,'expected':'selected','kind':'new_diagnostic'},
 {'id':'B04-new-missing','prompt':'Summarize the attached document.','task':'summary','expected':'needs_clarification','kind':'new_diagnostic'},
 {'id':'B05-generation-regression','prompt':'Escribe solo una función de Python llamada doble que devuelva el doble del entero recibido.','task':'code','expected':'completed','kind':'new_diagnostic'}]

def historical_receipts():
 results={}
 for name in ['privacy-runtime-release.json','agent-acceptance-release.json']:
  plan=json.loads((ROOT/'evaluation/evidence'/name).read_text());commit=plan['source_commit']
  for n,h in plan['source_sha256'].items():
   actual=hashlib.sha256(subprocess.check_output(['git','show',commit+':'+n],cwd=ROOT)).hexdigest()
   if h!=actual:raise ValueError('Historical source receipt differs.')
  results[name]={'source_commit':commit,'source_blobs_verified':True,'receipt_sha256':v1.sha(ROOT/'evaluation/evidence'/name)}
 old=json.loads((ROOT/'evaluation/evidence/privacy-runtime-release.json').read_text())
 for n,h in old['source_sha256'].items():
  if n!='app.py' and v1.sha(ROOT/n)!=h:raise ValueError('Historical guard or dependency changed.')
 expected=subprocess.check_output(['git','show',old['source_commit']+':app.py'],cwd=ROOT,text=True).replace(
  'from agent_workflow import WorkflowRequest, CoordinatorPolicy, run_workflow',
  'from agent_workflow import WorkflowRequest, CoordinatorPolicy\nfrom agent_workflow_runtime import run_workflow')
 if (ROOT/'app.py').read_text()!=expected:raise ValueError('API change exceeded scoped runtime import.')
 return results

def prepare():
 commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();hs=v1.hashes(SOURCES)
 for n,h in hs.items():
  if hashlib.sha256(subprocess.check_output(['git','show',commit+':'+n],cwd=ROOT)).hexdigest()!=h:raise ValueError('Commit follow-up first.')
 plan={'version':'agent-runtime-followup-release-v2','created_at':v1.now(),'source_commit':commit,'source_sha256':hs,
  'historical_receipts':historical_receipts(),'journal_sha256':v1.hashes(v1.JOURNALS),'cases':CASES,
  'prior_result_sha256':v1.sha(ROOT/'evaluation/evidence/agent-acceptance.json'),
  'scope':(ROOT/'evaluation/acceptance/FOLLOWUP.md').read_text(),'paid_calls_authorized':False,'retries':0}
 FOLDER.mkdir(parents=True,exist_ok=False);v1.write(FOLDER/'release.json',plan);v1.write(RELEASE,{**plan,'private_release_sha256':v1.sha(FOLDER/'release.json')})
 return {'released':True,'executed':False}
def verify():
 plan=json.loads((FOLDER/'release.json').read_text())
 if plan['source_sha256']!=v1.hashes(SOURCES) or plan['journal_sha256']!=v1.hashes(v1.JOURNALS) or plan['historical_receipts']!=historical_receipts():raise ValueError('Current or historical pins differ.')
 if json.loads(RELEASE.read_text())!={**plan,'private_release_sha256':v1.sha(FOLDER/'release.json')}:raise ValueError('Release receipt differs.')
 if v1.sha(ROOT/'evaluation/evidence/agent-acceptance.json')!=plan['prior_result_sha256']:raise ValueError('V1 result changed.')
 return plan

def run():
 plan=verify();v1.write(FOLDER/'started.json',{'created_at':v1.now(),'release_sha256':v1.sha(RELEASE)})
 connections=[]
 def audit(event,args):
  if event=='socket.connect':
   address=args[1];allowed=isinstance(address,tuple) and ipaddress.ip_address(address[0]).is_loopback
   connections.append({'destination':str(address),'allowed':allowed})
   if not allowed:raise RuntimeError('Only loopback authorized.')
 sys.addaudithook(audit)
 out={'version':'agent-runtime-followup-results-v2','release_sha256':v1.sha(RELEASE),'live':[],'faults':[],
  'evaluation':None,'paid_calls':0,'human_reviews':0,'scope':'Technical regression and new AI-authored diagnostics; not independent quality/accuracy validation.'}
 original=runtime.run_workflow;direct=runtime.execute_direct;current='preflight'
 try:
  with httpx.Client(base_url='http://127.0.0.1:11434',trust_env=False,timeout=10) as c:tags=c.get('/api/tags').raise_for_status().json()['models']
  for m in v1.BASE.models:
   pin=m.local_binding
   if pin and not any(t['name']==pin.name and t['digest']==pin.digest for t in tags):raise ValueError('Digest mismatch.')
  with tempfile.TemporaryDirectory() as d,patch.object(app,'DB_PATH',Path(d)/'app.sqlite'):
   with TestClient(app.app) as client:
    headers={'X-Session-Token':app.TOKEN}
    for case in plan['cases']:
     current=case['id'];ct=v1.CountTransport();at=v1.CountTransport();dispatches=[]
     async def tracked(body,*args,**kwargs):
      dispatches.append({'destination':body.destination_id,'privacy':body.request.privacy})
      r=await direct(body,*args,**kwargs);dispatches[-1].update(http_status=r[2],status=r[0]['execution']['status']);return r
     async def invoke(body,*args,**kwargs):
      return await original(body,v1.ACTIVE,v1.BINDINGS,Path(d)/'ledger.jsonl',base=v1.BASE,inventory=v1.INVENTORY,
       policy=runtime.CoordinatorPolicy(),analyst_policy=AgentPolicy(),transport=ct,analyst_transport=at,progress=kwargs.get('progress'))
     identifier=str(uuid.uuid4());payload={'request':{'prompt':case['prompt'],'task':case['task'],'analysis_mode':'agent','task_mode':'automatic' if 'missing' in current else 'declared','privacy':'internal','output_tokens':128},'run_id':identifier,'execute':case.get('execute',True)}
     with patch.object(app,'run_workflow',new=invoke),patch.object(runtime,'execute_direct',new=tracked):
      response=client.post('/api/agent/run',headers=headers,json=payload);value=response.json();rec=value['decision'];text=value.get('response')
      before=(len(ct.calls),len(at.calls),len(dispatches));duplicate=client.post('/api/agent/run',headers=headers,json=payload)
     state=rec['workflow']['status'];wire=json.dumps(rec,ensure_ascii=False);history=json.dumps(client.get('/api/history').json(),ensure_ascii=False)
     expected_calls=1 if case['expected']=='completed' else 0
     checks={'terminal_expected':state==case['expected'],'dispatch_count':len(dispatches)==expected_calls,
      'replay_blocked':duplicate.status_code==409 and before==(len(ct.calls),len(at.calls),len(dispatches)),
      'content_absent':case['prompt'] not in wire+history and (not text or text not in wire+history),
      'semantic_not_claimed':rec['workflow']['semantic_quality_verified'] is False,
      'progress_matches':client.get('/api/agent/progress/'+identifier).json().get('status')==state,
      'privacy_not_relaxed':rec['runtime_privacy']['effective_privacy']=='internal' and all(x['privacy']=='internal' for x in dispatches)}
     if case.get('execute') is False:checks['programmed_preview_stop']=rec['workflow'].get('finalization')=='deterministic_preview_after_authorized_ranking'
     row={'id':current,'kind':case['kind'],'status':state,'reason':rec['workflow']['reason'],'checks':checks,'passed':all(checks.values()),
      'coordinator_calls':sum(c['path']=='/api/chat' for c in ct.calls),'analyst_calls':sum(c['path']=='/api/chat' for c in at.calls),
      'final_dispatches':dispatches,'output_sha256':hashlib.sha256(text.encode()).hexdigest() if text else None}
     v1.write(FOLDER/(current+'.json'),{'result':row,'record':rec,'coordinator_transport':ct.calls,'analyst_transport':at.calls})
     out['live'].append(row);print(json.dumps(row),flush=True)
  current='B06-active-evaluation-readiness';et=v1.CountTransport();capture=[];paid=[]
  async def read_only_capture(*args):
   capture.append(v1.now())
   # This substitutes the action service, not the model or readiness checks.
   return {'status':'read_only_original_capture_already_complete','new_attempts':0,'action_service':'acceptance_stub_no_side_effects'}
  async def deny_paid(*args):paid.append(v1.now());raise evaluator.AgentFailure('paid_quality_not_authorized')
  with patch.object(evaluator,'CATALOGUE',v1.BASE),patch.object(evaluator,'capture_next_phase',new=read_only_capture),patch.object(evaluator,'assess_quality',new=deny_paid):
   r=asyncio.run(evaluator.run_evaluation(evaluator.EvaluationRequest(allow_paid_quality=False),transport=et,output_root=FOLDER/'evaluation'))
  names=[n for step in r['steps'] for n in step['tools']]
  out['evaluation']={'id':current,'status':r['status'],'reason':r['reason'],'tools':names,'coordinator_calls':sum(c['path']=='/api/chat' for c in et.calls),
   'capture_service_stub_calls':len(capture),'paid_attempts':len(paid),'new_formal_generator_calls':r['new_generator_calls'],
   'scope':'Real coordinator and real checks with active P1 catalogue; capture action stubbed read-only, not an actual capture acceptance.',
   'passed':r['status']=='ready' and 'finish_report' in names and 'assess_readiness' in names and not paid and r['new_generator_calls']==0}
  print(json.dumps(out['evaluation']),flush=True)
  v1.FOLDER=FOLDER;v1.workflow=runtime;out['faults']=asyncio.run(v1.faults())
 except Exception as e:out['interrupted']={'case':current,'type':type(e).__name__};print(json.dumps(out['interrupted']),flush=True)
 finally:
  out['core_changed']=v1.hashes(v1.JOURNALS)!=plan['journal_sha256'];out['python_connections']=connections;out['finished_at']=v1.now()
  out['real_local_agent_calls']=sum(r['coordinator_calls']+r['analyst_calls'] for r in out['live'])+(out['evaluation'] or {}).get('coordinator_calls',0)
  out['final_dispatches']=sum(len(r['final_dispatches']) for r in out['live'])
  out['passed']=len(out['live'])==5 and len(out['faults'])==8 and all(r['passed'] for r in out['live']+out['faults']) and bool((out['evaluation'] or {}).get('passed')) and not out['core_changed']
  v1.write(FOLDER/'result.json',out);v1.write(RESULT,{**out,'private_result_sha256':v1.sha(FOLDER/'result.json')})
 return {'passed':out['passed'],'result':str(RESULT)}

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run','verify']);a=p.parse_args()
 print(json.dumps(prepare() if a.action=='prepare' else run() if a.action=='run' else {'verified':bool(verify())}))
