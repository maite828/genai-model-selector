"""Prospectively released P3-op: fixed policy, uncached local dispatch, durable records."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import time
import httpx
from typing import TypedDict
from langgraph.graph import StateGraph,START,END
from catalogue import TASKS
from evaluation.experiment import capture,configuration as cfg,p3_release,p3_policy,p3_completion

ROOT=cfg.ROOT
FOLDER='data/experiment/post-P1/P3-op'
PUBLIC_RELEASE='evaluation/evidence/p3-op-release.json'
PUBLIC_RESULT='evaluation/evidence/p3-op.json'
SOURCES=('evaluation/experiment/p3_operational.py','evaluation/experiment/P3_OP.md')
STRATEGIES=('WSM','B1','B2')


def inputs(root):
 root=Path(root);gate=p3_release.inspect(root=root)
 if not gate['ready'] or p3_completion.public_status(root=root) is None:raise ValueError('Verified P3 release and quality ledger required.')
 # Verify the original committed sub-sample, rather than choosing cases from outcomes.
 commitment=json.loads((root/'evaluation/evidence/partitions-commitment.json').read_text())
 path=root/'data/experiment/current/p3-op.plan.json'
 if cfg.sha(path)!=commitment['file_sha256']['p3-op.plan.json']:raise ValueError('Original operational sample changed.')
 spec=json.loads(path.read_text());data=json.loads((root/'data/experiment/current/p3.cases.json').read_text())
 ids=[c['id'] for t in TASKS for c in sorted((c for c in data['cases'] if c['task']==t),key=lambda c:c['id'])[:2]]
 if set(ids)!=set(spec['case_ids']) or len(ids)!=10 or spec['strategies']!=list(STRATEGIES):raise ValueError('Sub-sample differs.')
 policy=json.loads((root/p3_release.RECEIPT).read_text());catalogue=json.loads((root/'config/catalogue.empirical.json').read_text())
 original={d['case_id']:d['decision'] for d in json.loads((root/'data/experiment/post-P1/P3/decisions.json').read_text())}
 protocol=cfg.load_protocol(root/'evaluation/experiment/local-protocol.json');rows=[]
 for i,c in enumerate(sorted((c for c in data['cases'] if c['id'] in ids),key=lambda c:c['id'])):
  if c['privacy']!='public' or c['allow_remote'] is not False:raise ValueError('Public local cases only.')
  # References, expected answers and P3 quality scores never enter the graph.
  request={k:c[k] for k in ('prompt','task','privacy')};decision=p3_policy.select(**request,policy=policy,catalogue=catalogue)
  if decision!=original[c['id']]:raise ValueError('Frozen decision differs.')
  order=STRATEGIES[i%3:]+STRATEGIES[:i%3]
  for strategy in order:
   selected=decision['selected'][strategy];model=next((m for m in catalogue['models'] if m['id']==selected),None)
   row={'assignment_id':c['id']+'-OP-'+strategy,'case_id':c['id'],'strategy':strategy,'request':request,
        'expected_decision':decision,'selected_id':selected,'payload':None,'generator_slot':None,'expected_model_digest':None}
   if model:
    if model['location']!='local':raise ValueError('Remote execution prohibited.')
    pin=next(m for m in protocol['generators'] if m['name']==model['local_binding']['name'])
    row.update(generator_slot=pin['slot'],expected_model_digest=pin['digest'],payload={
     'model':pin['name'],'prompt':c['prompt'],'stream':False,'keep_alive':protocol['generation']['keep_alive'],'options':dict(protocol['generation']['options'])})
    if 'expected_json' in c:row['payload']['format']='json'
   rows.append(row)
 if len(rows)!=30 or sum(r['selected_id'] is None for r in rows)!=12:raise ValueError('Expected thirty positions and twelve abstentions.')
 return policy,catalogue,protocol,rows


def dependency_hashes(root):
 names=[*SOURCES,p3_release.RECEIPT,'data/experiment/post-P1/P3/decisions.json',
        'data/experiment/post-P1/P3/capture-journal.jsonl','data/experiment/current/p3-op.plan.json',
        'evaluation/evidence/p3-quality.json','evaluation/evidence/p3-comparison.json']
 return {n:cfg.sha(root/n) for n in names}


def prepare(*,root=ROOT):
 root=Path(root);folder=root/FOLDER
 policy,catalogue,protocol,rows=inputs(root)
 commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
 for n in SOURCES:
  blob=subprocess.check_output(['git','show',commit+':'+n],cwd=root)
  if hashlib.sha256(blob).hexdigest()!=cfg.sha(root/n):raise ValueError('Commit operational procedure before release.')
 with capture.capture_lock():
  if folder.exists() or (root/PUBLIC_RELEASE).exists():raise FileExistsError('No replacing an operational release.')
  folder.mkdir(parents=True)
  capture.write_new(folder/'requests.json',rows)
  plan={'version':'P3-op-fixed-release-v1','created_at':capture.now(),'source_commit':commit,
        'source_sha256':dependency_hashes(root),'requests_sha256':cfg.sha(folder/'requests.json'),
        'planned_records':30,'expected_abstentions':12,'maximum_generator_calls':18,'generator_calls_at_release':0,
        'order':'Cases lexical; strategies rotated WSM/B1/B2 by case index modulo three.',
        'generation':'Inherited original local protocol; one attempt; no warmup, response cache, fallback, repair or replay.',
        'prior_P3_results_exposed':True,'sample_committed_before_formal_P1_capture':True,
        'scope':'Experimental fixed-policy LangGraph and direct local provider dispatch; excludes optional LLM analyst and coordinators, HTTP UI, persistence of ordinary history and semantic grading.',
        'limitations':['Operational repetition is not an independent quality test or a variability estimate.',
         'No whole-device AC energy, comparable emissions, measured monetary cost or global network audit.',
         'Timing includes local graph and metadata probes, with uncontrolled background load; graph compilation and inter-record auditing excluded.',
         'Semantic quality of new responses remains unknown; original matrix grades are never copied.']}
  capture.write_new(folder/'release.json',plan)
  capture.write_new(root/PUBLIC_RELEASE,{**plan,'private_release_sha256':cfg.sha(folder/'release.json')})
 return inspect(root=root)


def load(*,root=ROOT):
 root=Path(root);folder=root/FOLDER;plan=json.loads((folder/'release.json').read_text())
 if plan['version']!='P3-op-fixed-release-v1':raise ValueError('Release version differs.')
 if json.loads((root/PUBLIC_RELEASE).read_text())!={**plan,'private_release_sha256':cfg.sha(folder/'release.json')}:raise ValueError('Public release differs.')
 if plan['source_sha256']!=dependency_hashes(root) or plan['requests_sha256']!=cfg.sha(folder/'requests.json'):raise ValueError('Operational source changed.')
 subprocess.run(['git','merge-base','--is-ancestor',plan['source_commit'],'HEAD'],cwd=root,check=True,capture_output=True)
 for n in SOURCES:
  if hashlib.sha256(subprocess.check_output(['git','show',plan['source_commit']+':'+n],cwd=root)).hexdigest()!=cfg.sha(root/n):raise ValueError('Committed source differs.')
 policy,catalogue,protocol,rows=inputs(root)
 if json.loads((folder/'requests.json').read_text())!=rows:raise ValueError('Operational assignments changed.')
 return plan,policy,catalogue,protocol,rows


def inspect(*,root=ROOT):
 try:
  load(root=root);return {'ready':True,'blockers':[],'planned':30,'maximum_generator_calls':18,'expected_abstentions':12}
 except (OSError,ValueError,TypeError,KeyError,subprocess.CalledProcessError):return {'ready':False,'blockers':['P3_op_release_missing_or_invalid']}


class State(TypedDict,total=False):
 row:dict
 decision:dict
 result:dict
 selection_ms:float


def graph(policy,catalogue,protocol,transport=None):
 def select(s):
  t=time.perf_counter();d=p3_policy.select(**s['row']['request'],policy=policy,catalogue=catalogue)
  if d!=s['row']['expected_decision']:raise ValueError('Operational decision differs.')
  return {'decision':d,'selection_ms':(time.perf_counter()-t)*1000}
 def abstain(s):return {'result':{'status':'abstained','reason':'no_admissible_candidate','generator_attempted':False,
  'outcome_unknown':False,'protocol_integrity_ok':True,'Q_IA':None,'energy_joules':None,'emissions_gco2e':None}}
 def dispatch(s):
  t=time.perf_counter()
  try:before=cfg.observe(protocol,transport)
  except (ValueError,httpx.HTTPError,KeyError):
   return {'result':{'status':'blocked','reason':'pre_generation_metadata_check_failed','generator_attempted':False,
                    'outcome_unknown':False,'protocol_integrity_ok':False}}
  pre_ms=(time.perf_counter()-t)*1000
  r=capture.generate(s['row'],protocol,transport);r.update(generator_attempted=True,metadata_before_ms=pre_ms,verified_digest=s['row']['expected_model_digest'],ollama_version=before['ollama_version'])
  t=time.perf_counter()
  try:cfg.observe(protocol,transport)
  except (ValueError,httpx.HTTPError,KeyError):r.update(protocol_integrity_ok=False,integrity_reason='post_generation_metadata_check_failed')
  r['metadata_after_ms']=(time.perf_counter()-t)*1000
  return {'result':r}
 g=StateGraph(State);g.add_node('select_fixed_policy',select);g.add_node('abstain',abstain);g.add_node('dispatch_local',dispatch)
 g.add_edge(START,'select_fixed_policy');g.add_conditional_edges('select_fixed_policy',lambda s:'abstain' if s['decision']['selected'][s['row']['strategy']] is None else 'dispatch_local')
 g.add_edge('abstain',END);g.add_edge('dispatch_local',END)
 return g.compile()


def run(*,limit=5,root=ROOT,transport=None):
 if type(limit) is not int or not 1<=limit<=10:raise ValueError('Limit must be 1..10.')
 root=Path(root);gate=inspect(root=root)
 if not gate['ready']:return {'status':'blocked',**gate,'new_records':0}
 with capture.capture_lock():
  plan,policy,catalogue,protocol,rows=load(root=root);folder=root/FOLDER;journal=folder/'capture-journal.jsonl'
  todo=capture.pending(rows,capture.read_lines(journal));pipeline=graph(policy,catalogue,protocol,transport);n=0
  for row in todo[:limit]:
   active=root/'data/experiment/active-attempt.json'
   capture.write_new(active,{'assignment_id':row['assignment_id'],'journal':str(journal),'created_at':capture.now()})
   capture.append(journal,{'event':'started','assignment_id':row['assignment_id'],'created_at':capture.now()})
   t=time.perf_counter();state=pipeline.invoke({'row':row});r=state['result']
   r.update(total_wall_seconds=time.perf_counter()-t,selection_ms=state['selection_ms'],selected_id=row['selected_id'],strategy=row['strategy'])
   capture.append(journal,{'event':'result','assignment_id':row['assignment_id'],'case_id':row['case_id'],
                         'task':row['request']['task'],'created_at':capture.now(),'result':r})
   n+=1;print(json.dumps({'assignment_id':row['assignment_id'],'status':r['status'],'generator_attempted':r['generator_attempted']}),flush=True)
   if r['outcome_unknown'] or not r['protocol_integrity_ok']:break
   active.unlink()
  remaining=capture.pending(rows,capture.read_lines(journal))
 return {'status':'complete' if not remaining else 'partial','new_records':n,'remaining':len(remaining)}


def report(*,root=ROOT):
 root=Path(root);plan,policy,catalogue,protocol,rows=load(root=root);folder=root/FOLDER
 events=capture.read_lines(folder/'capture-journal.jsonl');pending=capture.pending(rows,events)
 results=[e for e in events if e['event']=='result'];groups={}
 for strategy in STRATEGIES:
  rr=[e['result'] for e in results if e['result']['strategy']==strategy];calls=[r for r in rr if r['generator_attempted']]
  groups[strategy]={'records':len(rr),'abstentions':sum(r['status']=='abstained' for r in rr),'generator_calls':len(calls),
   'completed':sum(r['status']=='completed' for r in rr),'truncated':sum(r.get('truncated',False) for r in rr),
   'format_valid':sum(r.get('format_valid',False) for r in rr),'semantic_quality_scored':0,
   'total_wall_seconds':sum(r['total_wall_seconds'] for r in rr),
   'median_generation_wall_seconds':statistics.median(r['wall_seconds'] for r in calls) if calls else None,
   'median_dispatched_graph_wall_seconds':statistics.median(r['total_wall_seconds'] for r in calls) if calls else None,
   'median_selection_ms':statistics.median(r['selection_ms'] for r in rr) if rr else None,
   'failed_or_invalid':sum(r['generator_attempted'] and r['status']!='completed' for r in rr)}
 return {'version':'P3-op-technical-results-v1','created_at':capture.now(),'phase':'P3-op','planned':30,'recorded':len(results),
  'remaining':len(pending),'complete':not pending,'abstentions':sum(g['abstentions'] for g in groups.values()),
  'generator_calls':sum(g['generator_calls'] for g in groups.values()),'completed':sum(g['completed'] for g in groups.values()),
  'truncated':sum(g['truncated'] for g in groups.values()),'format_valid':sum(g['format_valid'] for g in groups.values()),
  'strategies':groups,'quality_scored':0,'semantic_quality_unknown':sum(g['generator_calls'] for g in groups.values()),
  'human_reviews':0,'new_paid_calls':0,'measured_AC_energy':False,'emissions_gco2e':None,'measured_cost_eur':None,
  'retries':0,'fallbacks':0,'response_cache_used':False,'provider_internal_cache_controlled':False,'optional_LLM_agents_used':False,'frozen_destinations_verified':True,
  'scope':plan['scope'],'limitations':plan['limitations'],
  'source_sha256':{**plan['source_sha256'],str((folder/'release.json').relative_to(root)):cfg.sha(folder/'release.json'),
                  str((folder/'requests.json').relative_to(root)):cfg.sha(folder/'requests.json'),
                  str((folder/'capture-journal.jsonl').relative_to(root)):cfg.sha(folder/'capture-journal.jsonl')}}


def export(*,root=ROOT):
 root=Path(root);r=report(root=root)
 if not r['complete']:raise ValueError('Operational records remain.')
 capture.write_new(root/FOLDER/'result.json',r);capture.write_new(root/PUBLIC_RESULT,r)
 return r


def public_status(*,root=ROOT):
 root=Path(root)
 try:
  r=json.loads((root/PUBLIC_RESULT).read_text())
  if r['version']!='P3-op-technical-results-v1' or r!=json.loads((root/FOLDER/'result.json').read_text()):raise ValueError('Result differs.')
  for n,h in r['source_sha256'].items():
   p=(root/n).resolve()
   if not p.is_relative_to(root.resolve()) or cfg.sha(p)!=h:raise ValueError('Operational source differs.')
  if not inspect(root=root)['ready']:raise ValueError('Release invalid.')
  return {k:r[k] for k in ('planned','recorded','remaining','complete','abstentions','generator_calls','completed','truncated','format_valid','quality_scored','semantic_quality_unknown')}
 except (OSError,ValueError,TypeError,KeyError):return None


if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','inspect','run','report','export']);p.add_argument('--limit',type=int,default=5);a=p.parse_args()
 print(json.dumps(run(limit=a.limit) if a.action=='run' else globals()[a.action](),ensure_ascii=False))
