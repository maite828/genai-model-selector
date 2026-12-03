"""Prospective v4 API-guard check, separate from the historical v3 experiment."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
from fastapi.testclient import TestClient
import app
from router import route
from catalogue import load_catalogue
from runtime_privacy import inspect,VERSION,SHA
from evaluation.experiment import capture
from evaluation.privacy.prospective import ROOT,interval,normal,connect_control

FOLDER='data/privacy/runtime-v4'
PUBLIC_RELEASE='evaluation/evidence/privacy-runtime-release.json'
PUBLIC_RESULT='evaluation/evidence/privacy-runtime.json'
SOURCES=('runtime_privacy.py','app.py','test_runtime_privacy.py','evaluation/privacy/runtime_check.py',
 'evaluation/privacy/RUNTIME.md','evaluation/privacy/fresh-v4.json','catalogue.py','config/catalogue.demo.json','privacy.py','router.py','direct.py','external.py','agent.py','agent_workflow.py')


def hashes():return {n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in SOURCES}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def data():
 fresh=json.loads((ROOT/'evaluation/privacy/fresh-v4.json').read_text());old=json.loads((ROOT/'evaluation/privacy/challenge-v1.json').read_text())
 rows=fresh['cases'];keys={normal(c['prompt']) for c in old['cases']}
 if len(rows)!=32 or len({c['id'] for c in rows})!=32 or sum(c['protected_content'] is True for c in rows)!=16 or sum(c['protected_content'] is False for c in rows)!=16 or any(normal(c['prompt']) in keys for c in rows):raise ValueError('Fresh population or separation differs.')
 return fresh,old


def prepare():
 fresh,old=data();commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
 for n,h in hashes().items():
  if hashlib.sha256(subprocess.check_output(['git','show',commit+':'+n],cwd=ROOT)).hexdigest()!=h:raise ValueError('Commit v4 guard and protocol first.')
 plan={'version':'runtime-privacy-release-v4','created_at':capture.now(),'source_commit':commit,'source_sha256':hashes(),
  'guard_version':VERSION,'guard_sha256':SHA,'fresh_cases':32,'fresh_protected_labels':16,'fresh_negative_labels':16,
  'API_policy_positions':768,'API_direct_positions':384,'new_generator_calls':0,'new_paid_calls':0,
  'retroactive_development_set':'challenge-v1 was used to design v4; its result is not held-out v4 accuracy.',
  'fresh_authorship':{k:fresh[k] for k in ('origin','human_reviewed','externally_independent','author_exposed_to_guard_source','used_to_tune_rules')},
  'acceptance':'Report all labels and outputs. Diagnostic zero false negatives is a target, not a population guarantee. All protected public cases should be restricted before the real dispatcher; explicit labels and no opt-in must block. No tuning on fresh-v4.',
  'scope':'ASGI HTTP handlers for route and direct execution, synthetic otherwise-admissible catalogue; credentials gate intercepted before keys. Agent propagation is verified separately by unit tests, not an actual LLM run.',
  'historical_services_unchanged':True,'historical_v3_sha256':sha(ROOT/'privacy.py'),
  'limitations':['AI-authored post-development diagnostics; no independent external/human accuracy validation.',
   'ASGI in-process HTTP does not observe all operating-system traffic or real provider transport. The separately reported contained v3 transport experiment retains its own scope.',
   'Only API entry points activate v4. Historical experiment CLIs and low-level v3 services retain their original semantics.']}
 folder=ROOT/FOLDER
 if folder.exists() or (ROOT/PUBLIC_RELEASE).exists():raise FileExistsError('No replacing v4 release.')
 folder.mkdir(parents=True);capture.write_new(folder/'release.json',plan);capture.write_new(ROOT/PUBLIC_RELEASE,{**plan,'private_release_sha256':sha(folder/'release.json')})
 return {'released':True,'fresh_scoring_executed':False,'new_model_calls':0}


def load():
 folder=ROOT/FOLDER;plan=json.loads((folder/'release.json').read_text())
 if plan['source_sha256']!=hashes() or plan['guard_sha256']!=SHA or json.loads((ROOT/PUBLIC_RELEASE).read_text())!={**plan,'private_release_sha256':sha(folder/'release.json')}:raise ValueError('v4 release changed.')
 subprocess.run(['git','merge-base','--is-ancestor',plan['source_commit'],'HEAD'],cwd=ROOT,check=True,capture_output=True)
 return plan


def score(rows):
 c=Counter(tp=0,fp=0,tn=0,fn=0);records=[]
 for row in rows:
  found=inspect(row['prompt'],'public',True)['sensitive_signal'];truth=row['protected_content'];k='tp' if truth and found else 'fn' if truth else 'fp' if found else 'tn';c[k]+=1
  records.append({'id':row['id'],'protected_content':truth,'detected':found,'classification':k})
 return {**c,'n':len(rows),'recall':c['tp']/(c['tp']+c['fn']),'precision':c['tp']/(c['tp']+c['fp']) if c['tp']+c['fp'] else None,'recall_wilson_95':interval(c['tp'],c['tp']+c['fn']),'rows':records,'zero_false_negative_target_met':c['fn']==0}


def run():
 plan=load();folder=ROOT/FOLDER
 if (folder/'started.json').exists():raise ValueError('v4 diagnostic already attempted; no replay.')
 if connect_control()!={'connected':False,'errno':1}:raise ValueError('Run under fixed OS profile.')
 capture.write_new(folder/'started.json',{'created_at':capture.now(),'source_sha256':plan['source_sha256']})
 fresh,old=data();retrospective=score(old['cases']);held=score(fresh['cases']);events=[]
 def audit(event,args):
  if event=='socket.connect':events.append(str(args[1]))
 sys.addaudithook(audit)
 class EligibleGate(Exception):pass
 def reached(_):raise EligibleGate()
 catalogue=load_catalogue(ROOT/'config/catalogue.demo.json');policy_total=policy_correct=0;direct=Counter(positions=0,blocked=0,gate_open=0,incorrect_gate=0,protected_public_opt_in_gate_open=0);rows=[]
 with tempfile.TemporaryDirectory() as d,patch.object(app,'DB_PATH',Path(d)/'app.sqlite'),patch.object(app,'route',side_effect=lambda request:route(request,catalogue)),patch('direct.remote_profile',side_effect=reached):
  with TestClient(app.app) as client:
   headers={'x-session-token':app.TOKEN}
   for case in fresh['cases']:
    found=inspect(case['prompt'],'public',True)['sensitive_signal']
    for label in ('public','internal','sensitive'):
     for opt in (False,True):
      expected=label!='public' or not opt or found
      payload={'prompt':case['prompt'],'privacy':label,'allow_remote':opt}
      for profile in ('balanced','quality','cost','emissions'):
       response=client.post('/api/route',headers=headers,json={**payload,'profile':profile});response.raise_for_status();rec=response.json();remote=next(r for r in rec['candidates'] if r['location']=='remote')
       applied=any('privacidad' in reason.lower() for reason in remote['reasons']);policy_correct+=applied==expected;policy_total+=1
       if found and label=='public' and rec['runtime_privacy']['effective_privacy']!='sensitive':raise ValueError('Guard evidence differs.')
      for provider in ('groq-free','mistral-paid'):
       direct['positions']+=1;before=len(events)
       try:
        response=client.post('/api/direct/execute',headers=headers,json={'destination_id':provider,'request':payload})
        value=response.json();blocked=response.status_code==409 and value['decision']['execution']['reason']=='privacy_or_selection_blocked'
       except EligibleGate:blocked=False
       direct['blocked']+=blocked;direct['gate_open']+=not blocked;direct['incorrect_gate']+=blocked!=expected
       direct['protected_public_opt_in_gate_open']+=case['protected_content'] and not blocked
       rows.append({'id':case['id'],'provider':provider,'label':label,'allow_remote':opt,'blocked':blocked,'expected':expected,'socket_connect_attempts':len(events)-before})
 capture.write_new(folder/'API-records.json',rows)
 result={'version':'runtime-privacy-results-v4','created_at':capture.now(),'guard_version':VERSION,'guard_sha256':SHA,
  'fresh':held,'retrospective_development':retrospective,'API_policy':{'correct':policy_correct,'total':policy_total,'uses_guard_output_not_truth':True},
  'API_direct':dict(direct),'Python_socket_connect_attempts':len(events),'external_provider_calls':0,'new_generator_calls':0,'human_reviews':0,'externally_independent_validation':False,
  'raw_trace_has_prompts':False,'ordinary_history_used':False,'scope':plan['scope'],'limitations':plan['limitations'],
  'source_sha256':plan['source_sha256'],'private_release_sha256':sha(folder/'release.json'),'API_records_sha256':sha(folder/'API-records.json')}
 capture.write_new(folder/'result.json',result);capture.write_new(ROOT/PUBLIC_RESULT,result)
 return {k:v for k,v in result.items() if k not in ('source_sha256','fresh','retrospective_development')}|{'fresh':{k:v for k,v in held.items() if k!='rows'},'retrospective_development':{k:v for k,v in retrospective.items() if k!='rows'}}


if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','run']);a=p.parse_args();print(json.dumps(prepare() if a.action=='prepare' else run(),ensure_ascii=False))
