"""Bounded trace audit without new model calls; historical failures stay failures."""
import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path
import subprocess
import tempfile
from unittest.mock import patch
from fastapi.testclient import TestClient
import app
from catalogue import load_catalogue
from router import route
from evaluation.acceptance import run as acceptance

ROOT=acceptance.ROOT
FOLDER=ROOT/'data/acceptance/software-review-v1'
RELEASE=ROOT/'evaluation/evidence/software-review-release.json'
RESULT=ROOT/'evaluation/evidence/software-review.json'
SOURCES=('app.py','router.py','catalogue.py','runtime_privacy.py','agent_workflow_runtime.py',
 'src/main.js','src/decision-presentation.js','index.html','tests/decision-presentation.test.js',
 'README.md','requirements.lock','requirements.qa.txt','package-lock.json','run_local.py','operational_catalogue.py',
 'evaluation/acceptance/software_review.py','evaluation/acceptance/SOFTWARE_REVIEW.md')
CATALOGUE=load_catalogue(ROOT/'config/catalogue.empirical.json')

def prepare():
 commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();hs=acceptance.hashes(SOURCES)
 for n,h in hs.items():
  if hashlib.sha256(subprocess.check_output(['git','show',commit+':'+n],cwd=ROOT)).hexdigest()!=h:raise ValueError('Commit audit scope first.')
 plan={'version':'software-review-release-v1','source_commit':commit,'source_sha256':hs,'created_at':acceptance.now(),
  'core_journal_sha256':acceptance.hashes(acceptance.JOURNALS),'matrix_positions':360,'historical_agent_records':12,
  'new_model_calls_authorized':False,'new_paid_calls_authorized':False,'scope':'evaluation/acceptance/SOFTWARE_REVIEW.md'}
 FOLDER.mkdir(parents=True,exist_ok=False);acceptance.write(FOLDER/'release.json',plan);acceptance.write(RELEASE,{**plan,'private_release_sha256':acceptance.sha(FOLDER/'release.json')})
 return {'released':True,'executed':False}

def check_record(record):
 errors=[];workflow=record.get('workflow');agent=record.get('agent');rows=record['candidates'];selected=record.get('selected')
 ranked=not workflow or any('rank_candidates' in s['tools'] for s in workflow['steps'])
 if agent and agent.get('status') in ('failed','needs_clarification'):ranked=False
 eligible=[c for c in rows if c['eligible']]
 if selected:
  if not selected['eligible'] or not any(c['id']==selected['id'] and c['eligible'] for c in rows):errors.append('selected_not_admissible')
  if not ranked:errors.append('selection_without_ranking')
  if selected['location']=='remote' and (record['analysis']['local_only'] or record.get('runtime_privacy',{}).get('local_only')):errors.append('remote_privacy_violation')
  expected=sorted(eligible,key=lambda c:(-c['score'],c['cost'],c['id']))[0]
  if selected['id']!=expected['id']:errors.append('winner_differs_from_recorded_scores')
 for c in rows:
  if c['emissions'] is not None or c['normalized']['emissions'] is not None:errors.append('unknown_environment_imputed')
  if not c['eligible'] and c['score'] is not None:errors.append('excluded_candidate_scored')
  if c['eligible']:
   computed=0
   for i,key in enumerate(('quality','cost','emissions')):
    if c['normalized'][key] is None:continue
    low,high=record['bounds'][key];u=(c[key]-low)/(high-low) if high>low else 1
    if key!='quality' and high>low:u=1-u
    if not math.isclose(c['normalized'][key],u,abs_tol=1e-12):errors.append('normalized_value_differs')
    contribution=u*record['weights'][i];computed+=contribution
    if not math.isclose(c['contributions'][i],contribution,abs_tol=1e-12):errors.append('contribution_differs')
   if not math.isclose(c['score'],computed,abs_tol=1e-12):errors.append('score_differs')
 if workflow:
  if workflow['tool_calls']!=sum(len(s['tools']) for s in workflow['steps']):errors.append('tool_count_differs')
  if workflow['semantic_quality_verified']:errors.append('semantic_quality_claimed')
  if record.get('execution') and len(record['execution'].get('attempts',[]))>1:errors.append('multiple_dispatches')
 return sorted(set(errors))

def run():
 plan=json.loads((FOLDER/'release.json').read_text())
 if acceptance.hashes(SOURCES)!=plan['source_sha256']:raise ValueError('Review sources changed.')
 acceptance.write(FOLDER/'started.json',{'created_at':acceptance.now()});out={'version':'software-review-results-v1','source_commit':plan['source_commit'],
  'matrix':[],'historical_agent_traces':[],'new_model_calls':0,'new_paid_calls':0,'human_reviewers':0}
 connections=[]
 def audit(event,args):
  if event=='socket.connect':connections.append(str(args[1]));raise RuntimeError('No socket connections authorized in ASGI audit.')
 import sys;sys.addaudithook(audit)
 try:
  with tempfile.TemporaryDirectory() as d,patch.object(app,'DB_PATH',Path(d)/'app.sqlite'),patch.object(app,'route',side_effect=lambda r:route(r,CATALOGUE)):
   with TestClient(app.app) as client:
    headers={'X-Session-Token':app.TOKEN}
    for i,(task,profile,privacy,opt,budget,quality) in enumerate(itertools.product(('knowledge','reasoning','code','summary','writing'),('balanced','quality','cost'),('public','internal','sensitive'),(False,True),(0,.02),(0,1)),1):
     prompt=f'Control sintético de selección número {i}; sin información personal.'
     res=client.post('/api/route',headers=headers,json={'prompt':prompt,'task':task,'profile':profile,'privacy':privacy,'allow_remote':opt,'max_cost':budget,'min_quality':quality,'output_tokens':128})
     res.raise_for_status();rec=res.json();errors=check_record(rec)
     if prompt in json.dumps(rec,ensure_ascii=False):errors.append('prompt_in_trace')
     if (budget==0 or quality==1) and rec['selected'] is not None:errors.append('constraint_not_applied')
     with app.database() as c:stored=json.loads(c.execute('SELECT body FROM decisions WHERE id=?',(rec['id'],)).fetchone()[0])
     if stored!=rec:errors.append('persisted_record_differs')
     out['matrix'].append({'position':i,'task':task,'profile':profile,'privacy':privacy,'allow_remote':opt,'budget':budget,'quality':quality,'record_id':rec['id'],'status':rec['status'],'errors':errors})
    history=client.get('/api/history').raise_for_status().json();out['history_limit_observed']=len(history)
    if len(history)!=100:raise ValueError('History retention window differs.')
  for folder,pattern in [('agents-v1','A*.json'),('agents-v2','B*.json')]:
   for p in sorted((ROOT/'data/acceptance'/folder).glob(pattern)):
    data=json.loads(p.read_text());rec=data['record'];errors=check_record(rec)
    row={'case':data['result']['id'],'record_sha256':acceptance.sha(p),'workflow_status':rec['workflow']['status'],'original_case_passed':data['result']['passed'],'errors':errors}
    out['historical_agent_traces'].append(row)
 except Exception as e:out['interrupted']={'type':type(e).__name__}
 finally:
  out['core_unchanged']=acceptance.hashes(acceptance.JOURNALS)==plan['core_journal_sha256'];out['socket_attempts']=connections
  out['passed']=len(out['matrix'])==360 and len(out['historical_agent_traces'])==12 and not connections and out['core_unchanged'] and not any(x['errors'] for x in out['matrix']+out['historical_agent_traces']) and 'interrupted' not in out
  out['finished_at']=acceptance.now();acceptance.write(FOLDER/'result.json',out);acceptance.write(RESULT,{**out,'private_result_sha256':acceptance.sha(FOLDER/'result.json')})
 return {'passed':out['passed'],'matrix_positions':len(out['matrix']),'historical_records':len(out['historical_agent_traces']),'discrepancies':[(r.get('case',r.get('position')),r['errors']) for r in out['matrix']+out['historical_agent_traces'] if r['errors']], 'interrupted':out.get('interrupted')}

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);a=p.parse_args();print(json.dumps(prepare() if a.action=='prepare' else run()))
