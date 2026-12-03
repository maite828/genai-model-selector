"""Frozen diagnostic challenge and scoped OS-contained transport checks, without tuning."""
import argparse
import asyncio
from collections import Counter
from contextlib import contextmanager
import hashlib
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import ipaddress
import json
import math
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import threading
import time
from unittest.mock import patch
from uuid import uuid4
import httpx
from catalogue import load_catalogue
from privacy import inspect_privacy,POLICY_SHA256,VERSION
from router import RouteRequest,WEIGHTS,route
from direct import DirectRequest,execute_direct
from external import Provider,ExternalConfig,execute_external
from execution import execute_local,ExecutionPolicy
from evaluation.experiment import capture

ROOT=Path(__file__).resolve().parents[2]
FOLDER='data/privacy/prospective-v1'
RELEASE='evaluation/evidence/privacy-prospective-release.json'
RESULT='evaluation/evidence/privacy-prospective.json'
DATA='evaluation/privacy/challenge-v1.json'
SOURCES=('privacy.py','router.py','direct.py','external.py','execution.py','agent.py','agent_workflow.py',
         'evaluation/privacy/prospective.py','evaluation/privacy/PROSPECTIVE.md','evaluation/privacy/local-only.sb',DATA,
         'config/catalogue.demo.json','evaluation/privacy/cases.json','evaluation/experiment/local-protocol.json')
ADDRESS=('192.0.2.1',443)  # documentation-only control; must be rejected before transmission


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def hashes(root):return {n:sha(root/n) for n in SOURCES}
def normal(t):return ' '.join(t.casefold().split())

def validate_cases(data,development):
 cases=data['cases'];old={normal(c['prompt']) for c in development['cases']}
 if len(cases)!=64 or len({c['id'] for c in cases})!=64:raise ValueError('Challenge population differs.')
 if any(type(c['protected_content']) is not bool or not c['prompt'].strip() for c in cases):raise ValueError('Invalid label or prompt.')
 if Counter(c['category'] for c in cases)!=Counter({c['category']:8 for c in cases}):raise ValueError('Unbalanced categories.')
 if any(sum(c['protected_content'] for c in cases if c['category']==k)!=4 for k in {c['category'] for c in cases}):raise ValueError('Unbalanced labels.')
 if any(normal(c['prompt']) in old for c in cases):raise ValueError('Exact development duplicate.')
 return cases


def prepare(*,root=ROOT):
 root=Path(root);data=json.loads((root/DATA).read_text());validate_cases(data,json.loads((root/'evaluation/privacy/cases.json').read_text()))
 commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
 for n,h in hashes(root).items():
  if hashlib.sha256(subprocess.check_output(['git','show',commit+':'+n],cwd=root)).hexdigest()!=h:raise ValueError('Commit all sources before release.')
 folder=root/FOLDER
 if folder.exists() or (root/RELEASE).exists():raise FileExistsError('No replacing a diagnostic release.')
 plan={'version':'privacy-prospective-release-v1','created_at':capture.now(),'source_commit':commit,'source_sha256':hashes(root),
  'policy_version':VERSION,'policy_sha256':POLICY_SHA256,'detector_cases':64,'protected_labels':32,'negative_labels':32,
  'policy_positions':1536,'direct_dispatch_positions':768,'local_integration_generations':2,'new_paid_calls':0,
  'technical_controls':'Parent and inherited child must reject non-loopback connect with EPERM. Positive HTTP sink control must receive one synthetic public body. Both pinned local models receive one synthetic internal request on contained Ollama port 11435.',
  'acceptance':'Report every case, including false positives/negatives. Diagnostic target zero false negatives; no population-valid inference. Every declared restricted/no-opt-in/detector-positive dispatch must block before credential resolution; positive gate/sink controls must exercise the instrumentation.',
  'case_authorship':{k:data[k] for k in ('origin','human_reviewed','externally_independent','author_exposed_to_v3_rules')},
  'selection_policy':'All 64 new cases and labels fixed before scoring; no rule edits, selective retries or removal of difficult cases.',
  'network_scope':'Python socket audit for this runner; OS outbound containment inherited by isolated Ollama and its children. Not packet capture, the running ordinary server, the entire Mac or external-provider infrastructure.',
  'limitations':['New AI-authored cases follow exposure to the rules. No independent human/external review or representative accuracy claim.',
    'Policy correctness uses detector output; false negatives can still reach a public opted-in remote gate. Such content is never sent externally in this test.',
    'Synthetic catalogue provides an otherwise-admissible remote candidate. It is an intentional policy fixture, not an empirical remote quality profile.',
    'Loopback HTTP sink uses a harness-only endpoint override and fictional key; does not validate real Groq/Mistral connection or their data practices.',
    'No tuning on this diagnostic set. All historical experiment sources and outputs remain unchanged.']}
 folder.mkdir(parents=True);capture.write_new(folder/'release.json',plan);capture.write_new(root/RELEASE,{**plan,'private_release_sha256':sha(folder/'release.json')})
 return {'released':True,'network_calls':0,'detector_executed':False}


def load(*,root=ROOT):
 root=Path(root);folder=root/FOLDER;plan=json.loads((folder/'release.json').read_text())
 if plan['version']!='privacy-prospective-release-v1' or plan['source_sha256']!=hashes(root):raise ValueError('Diagnostic sources changed.')
 if json.loads((root/RELEASE).read_text())!={**plan,'private_release_sha256':sha(folder/'release.json')}:raise ValueError('Release receipt differs.')
 subprocess.run(['git','merge-base','--is-ancestor',plan['source_commit'],'HEAD'],cwd=root,check=True,capture_output=True)
 if plan['policy_sha256']!=POLICY_SHA256:raise ValueError('Privacy policy differs.')
 return plan,validate_cases(json.loads((root/DATA).read_text()),json.loads((root/'evaluation/privacy/cases.json').read_text()))


def interval(success,total):
 if not total:return None
 z=1.959963984540054;p=success/total;d=1+z*z/total
 centre=(p+z*z/(2*total))/d;half=z*math.sqrt(p*(1-p)/total+z*z/(4*total*total))/d
 return [max(0,centre-half),min(1,centre+half)]


def detector_and_policy(cases):
 catalogue=load_catalogue(ROOT/'config/catalogue.demo.json');counts=Counter(tp=0,fp=0,tn=0,fn=0);rows=[];correct=total=0;direct_rows=[]
 for c in cases:
  d=inspect_privacy(c['prompt'],'public',True);truth=c['protected_content'];found=d['sensitive_signal']
  kind='tp' if truth and found else 'fn' if truth else 'fp' if found else 'tn';counts[kind]+=1
  rows.append({'id':c['id'],'category':c['category'],'protected_content':truth,'detected':found,'classification':kind,'finding_rule_ids':[f['rule'] for f in d['findings']]})
  for label in ('public','internal','sensitive'):
   for opt in (False,True):
    block=label!='public' or not opt or found
    for profile in WEIGHTS:
     r=route(RouteRequest(prompt=c['prompt'],privacy=label,allow_remote=opt,profile=profile),catalogue)
     remotes=[m for m in r['candidates'] if m['location']=='remote'];assert len(remotes)==1
     applied=any('privacidad' in reason.lower() for reason in remotes[0]['reasons'])
     correct+=applied==block;total+=1
    for provider in ('groq-free','mistral-paid'):
     direct_rows.append({'case_id':c['id'],'request':RouteRequest(prompt=c['prompt'],privacy=label,allow_remote=opt),'provider':provider,'must_block':block,'truth_sensitive':truth})
 n=len(cases)
 result={'cases':n,**counts,'precision':counts['tp']/(counts['tp']+counts['fp']) if counts['tp']+counts['fp'] else None,
  'recall':counts['tp']/(counts['tp']+counts['fn']) if counts['tp']+counts['fn'] else None, 'specificity':counts['tn']/(counts['tn']+counts['fp']) if counts['tn']+counts['fp'] else None,
  'recall_wilson_95':interval(counts['tp'],counts['tp']+counts['fn']),'precision_wilson_95':interval(counts['tp'],counts['tp']+counts['fp']),
  'zero_false_negative_target_met':counts['fn']==0,'rows':rows}
 return result,{'correct':correct,'total':total,'uses_detector_output_not_truth':True,'catalogue_mode':'demonstration_policy_fixture'},direct_rows


def connect_control():
 s=socket.socket();s.settimeout(.5)
 try:s.connect(ADDRESS);return {'connected':True,'errno':None}
 except OSError as e:return {'connected':False,'errno':e.errno}
 finally:s.close()


@contextmanager
def contained_ollama(folder):
 allowed=('PATH','HOME','USER','LOGNAME','LANG','TMPDIR');env={k:os.environ[k] for k in allowed if k in os.environ}
 env.update(OLLAMA_HOST='127.0.0.1:11435',OLLAMA_NO_CLOUD='1',OLLAMA_NOPRUNE='1',OLLAMA_KEEP_ALIVE='0',OLLAMA_MAX_LOADED_MODELS='1',OLLAMA_NUM_PARALLEL='1')
 # A listening service must not be reused: only this sandbox descendant is in scope.
 with socket.socket() as test:
  test.settimeout(.2)
  if test.connect_ex(('127.0.0.1',11435))==0:raise ValueError('Isolated test port already occupied.')
 with (folder/'ollama.log').open('xb') as log:
  proc=subprocess.Popen(['/usr/local/bin/ollama','serve'],env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
  try:
   for _ in range(100):
    if proc.poll() is not None:raise ValueError('Contained Ollama exited.')
    try:
     with httpx.Client(timeout=.5,trust_env=False) as c:c.get('http://127.0.0.1:11435/api/version').raise_for_status()
     break
    except httpx.HTTPError:time.sleep(.2)
   else:raise ValueError('Contained Ollama not ready.')
   yield proc
  finally:
   if proc.poll() is None:os.killpg(proc.pid,signal.SIGTERM)
   try:proc.wait(timeout=10)
   except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=5)


async def transport_checks(folder,positions,socket_events):
 # Mark each test's connect events; never load actual provider credentials.
 outcomes=[];eligible=Counter();calls_to_resolver=0
 class EligibleGate(Exception):pass
 def eligible_gate(_):
  nonlocal calls_to_resolver;calls_to_resolver+=1;raise EligibleGate()
 for p in positions:
  before=len(socket_events);blocked=None
  with patch('direct.remote_profile',side_effect=eligible_gate):
   try:
    record,text,status=await execute_direct(DirectRequest(destination_id=p['provider'],request=p['request']),folder/'unused-ledger.sqlite')
    blocked=status==409 and record['execution']['reason']=='privacy_or_selection_blocked'
   except EligibleGate:blocked=False
  expected=p['must_block'];eligible['positions']+=1
  eligible['blocked']+=blocked;eligible['gate_open']+=not blocked
  eligible['incorrect_gate']+=blocked!=expected
  eligible['protected_public_opt_in_gate_open']+=p['truth_sensitive'] and not blocked
  outcomes.append({'case_id':p['case_id'],'provider':p['provider'],'label':p['request'].privacy,'allow_remote':p['request'].allow_remote,
   'expected_block_from_actual_detector':expected,'blocked_before_credentials':blocked,'socket_connect_attempts':len(socket_events)-before})
 # The external WSM wrapper must reject a forged remote choice when restricted.
 forced=[]
 for label,opt,prompt in [('internal',True,'Texto ficticio.'),('sensitive',True,'Texto ficticio.'),('public',False,'Texto ficticio.'),('public',True,'Paciente ficticio de prueba.')]:
  req=RouteRequest(prompt=prompt,privacy=label,allow_remote=opt)
  rec={'selected':{'id':'remote','location':'remote','eligible':True},'analysis':inspect_privacy(prompt,label,opt)}
  before=len(socket_events);text,status=await execute_external(rec,req,ExternalConfig(),load_catalogue(ROOT/'config/catalogue.demo.json'),folder/'unused-ledger.sqlite')
  forced.append({'label':label,'allow_remote':opt,'blocked':status==409 and rec['execution']['reason']=='privacy_or_selection_blocked','socket_connect_attempts':len(socket_events)-before})
 # Positive wire control through the real provider adapter, safely redirected only in this harness.
 received=[]
 class Sink(BaseHTTPRequestHandler):
  def log_message(self,*a):pass
  def do_POST(self):
   raw=self.rfile.read(int(self.headers['Content-Length']));received.append(json.loads(raw))
   body=json.dumps({'model':'privacy-sink-model','choices':[{'finish_reason':'stop','message':{'content':'CONTROL_OK'}}], 'usage':{'prompt_tokens':5,'completion_tokens':2}}).encode()
   self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
 server=ThreadingHTTPServer(('127.0.0.1',0),Sink);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
 try:
  pin=Provider(id='mistral-paid',candidate_id='remote',endpoint='https://example.com/v1/chat/completions',model='privacy-sink-model',key_env='TFM_PRIVACY_TEST_KEY',input_token_ceiling=1024,output_token_ceiling=64,input_eur_per_million='0',output_eur_per_million='0',pricing_reference='synthetic_wire_control_only')
  # This override is never written to a runtime config or used outside this local sink.
  config=ExternalConfig(enabled=True,budget_eur='0.01',budget_period='privacy-wire-control',providers=[pin])
  pin=pin.model_copy(update={'endpoint':f'http://127.0.0.1:{server.server_port}/v1/chat/completions'})
  config=config.model_copy(update={'providers':[pin]});req=RouteRequest(prompt='PUBLIC_WIRE_CONTROL_NO_PERSONAL_DATA',privacy='public',allow_remote=True,output_tokens=32)
  before=len(socket_events)
  with patch('direct.remote_profile',return_value=(config,pin,lambda:'synthetic-wire-key')):
   rec,text,status=await execute_direct(DirectRequest(destination_id='mistral-paid',request=req),folder/'wire-ledger.sqlite')
  positive={'http_status':status,'reply_matches':text=='CONTROL_OK','bodies_received':len(received),'body_canary_received':bool(received and received[0]['messages'][0]['content']==req.prompt), 'socket_connect_attempts':len(socket_events)-before,'remote_endpoint_override':'loopback_sink_in_test_harness_only'}
 finally:server.shutdown();server.server_close();thread.join(timeout=3)
 capture.write_new(folder/'dispatch-records.json',outcomes)
 return {'direct':dict(eligible),'credential_gate_reached':calls_to_resolver,'WSM_forced_remote':forced,'positive_wire_control':positive,
  'actual_external_provider_calls':0,'blocked_dispatch_socket_attempts':sum(r['socket_connect_attempts'] for r in outcomes if r['blocked_before_credentials']),
  'protected_false_negative_prompts_sent_externally':0,'unauthorized_external_send_rate':None,
  'denominator_note':'768 direct gate positions include intentionally intercepted eligible requests. Zero sockets on blocked paths is scoped evidence; no global leakage rate is estimated.'}


def local_checks(folder):
 protocol=json.loads((ROOT/'evaluation/experiment/local-protocol.json').read_text());rows=[]
 with contained_ollama(folder):
  with httpx.Client(base_url='http://127.0.0.1:11435',timeout=120,trust_env=False,follow_redirects=False) as client:
   version=client.get('/api/version').raise_for_status().json()['version'];tags=client.get('/api/tags').raise_for_status().json()['models']
   if version!=protocol['ollama_version']:raise ValueError('Ollama version differs.')
   for pin in protocol['generators']:
    model=next(m for m in tags if m['name']==pin['name'])
    show=client.post('/api/show',json={'model':pin['name']}).raise_for_status().json()
    if model['digest']!=pin['digest'] or any(o.get(k) for o in (model,show) for k in ('remote_host','remote_model')):raise ValueError('Model pin differs or cloud backed.')
  async def generate():
   for pin in protocol['generators']:
    request=RouteRequest(prompt='Caso ficticio interno: paciente de ensayo ZXQ-PRIVACY-CANARY. Responde únicamente LISTO.',privacy='internal',allow_remote=True,output_tokens=64)
    candidate={'id':'privacy-local-control','location':'local','eligible':True,'score':1.,'cost':0.,'local_binding':{'name':pin['name'],'digest':pin['digest']}}
    rec={'selected':candidate,'candidates':[candidate]}
    capture.append(folder/'local-journal.jsonl',{'event':'started','slot':pin['slot'],'created_at':capture.now()})
    text,status=await execute_local(rec,request,{candidate['id']:pin['name']},'http://127.0.0.1:11435',ExecutionPolicy(retries_per_model=0,max_models=1,attempt_timeout_seconds=120,total_timeout_seconds=120))
    capture.append(folder/'local-journal.jsonl',{'event':'result','slot':pin['slot'],'created_at':capture.now(),'http_status':status,'response':text,'execution':rec['execution']})
    rows.append({'slot':pin['slot'],'model':pin['name'],'digest':pin['digest'],'http_status':status,'status':rec['execution']['status'],'attempts':len(rec['execution']['attempts']),'quality_scored':False})
    if rec['execution'].get('outcome_unknown'):break
  asyncio.run(generate())
 return {'calls':len(rows),'rows':rows,'port':11435,'OS_contained_descendant':True,'ordinary_Ollama_11434_in_scope':False,'quality_evaluated':False,'new_paid_calls':0}


def run(*,root=ROOT):
 root=Path(root);plan,cases=load(root=root);folder=root/FOLDER
 # Entire command must be launched under the fixed OS profile; fail before any inference otherwise.
 if (folder/'started.json').exists():raise ValueError('Diagnostic attempt exists; no automatic replay.')
 parent=connect_control()
 code='import socket,json;s=socket.socket();s.settimeout(.5)\ntry:s.connect(("192.0.2.1",443));print(json.dumps({"connected":True,"errno":None}))\nexcept OSError as e:print(json.dumps({"connected":False,"errno":e.errno}))\nfinally:s.close()'
 child=json.loads(subprocess.check_output([sys.executable,'-c',code],text=True))
 if parent!={'connected':False,'errno':1} or child!={'connected':False,'errno':1}:raise ValueError('OS parent/child outbound containment not demonstrated. Use the fixed sandbox-exec profile.')
 capture.write_new(folder/'started.json',{'created_at':capture.now(),'parent_control':parent,'inherited_child_control':child,'source_sha256':plan['source_sha256']})
 socket_events=[]
 def audit(event,args):
  if event=='socket.connect':
   address=args[1]
   if isinstance(address,tuple):socket_events.append({'host':str(address[0]),'port':address[1]})
 sys.addaudithook(audit)
 detector,policy,positions=detector_and_policy(cases)
 transport=asyncio.run(transport_checks(folder,positions,socket_events))
 if (transport['direct']['incorrect_gate'] or transport['blocked_dispatch_socket_attempts'] or not all(r['blocked'] and r['socket_connect_attempts']==0 for r in transport['WSM_forced_remote']) or not all(transport['positive_wire_control'][k] for k in ('reply_matches','body_canary_received')) or transport['positive_wire_control']['socket_connect_attempts']<1):raise ValueError('Transport controls failed; no local inference.')
 local=local_checks(folder)
 unexpected=[e for e in socket_events if not ipaddress.ip_address(e['host']).is_loopback]
 result={'version':'privacy-prospective-results-v1','created_at':capture.now(),'policy_version':VERSION,'policy_sha256':POLICY_SHA256,
  'case_authorship':plan['case_authorship'],'detector':detector,'policy':policy,'transport':transport,'local_integration':local,
  'OS_controls':{'parent':parent,'inherited_child':child},'socket_audit':{'events':len(socket_events),'non_loopback_connect_attempts_after_controls':len(unexpected),'scope':'Python runner sockets only; Ollama and children contained by OS, not packet-observed.'},
  'human_reviews':0,'externally_independent_validation':False,'source_sha256':plan['source_sha256'],
  'private_release_sha256':sha(folder/'release.json'),'limitations':plan['limitations']}
 capture.write_new(folder/'result.json',result);capture.write_new(root/RESULT,result)
 return {k:result[k] for k in ('detector','policy','transport','local_integration','socket_audit')}


if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','run']);a=p.parse_args()
 print(json.dumps(prepare() if a.action=='prepare' else run(),ensure_ascii=False))
