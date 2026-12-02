"""Bound P3 grading: isolated original fixtures, disclosed AI inspection and v4 judge."""
import argparse
import asyncio
import copy
import hashlib
import json
from pathlib import Path
import random
import subprocess
from unittest.mock import patch
from uuid import uuid4

from catalogue import TASKS
from external import execute_provider
from mistral_setup import CONFIG_PATH,reserved_eur,redact_thinking
from evaluation.experiment import capture,configuration as cfg,grade_open,grade_open_v2,factual_judge,code_checks
from evaluation.experiment import p1_single_judge as parent,quote_evidence,mistral_quality,grade_records
from evaluation.experiment.phase_capture import ROOT,digest
from evaluation.experiment.p3_release import inspect as inspect_freeze
from evaluation.experiment import p2_abstention
from evaluation.experiment.p3_capture import public_status as capture_report

VERSION='P3-quality-v1'
FOLDER=ROOT/'data/experiment/post-P1/P3-quality'
SOURCES=tuple(dict.fromkeys((*parent.SOURCES,'evaluation/experiment/quote_evidence.py',
 'evaluation/experiment/p3_quality.py','evaluation/experiment/code_checks.py','evaluation/experiment/code_runner.py',
 'evaluation/experiment/code_quality.py','evaluation/experiment/reasoning_quality.py','evaluation/experiment/p2-protocol.json','evaluation/experiment/p2_abstention.py',
 'evaluation/experiment/p3_release.py','evaluation/experiment/p3_capture.py','evaluation/experiment/p3_completion.py','evaluation/experiment/P3_QUALITY.md')))


def runner_source():
 text=code_checks.RUNNER.read_text()
 if text.count("allowed=('abs',")!=1:raise ValueError('Original runner differs.')
 return text.replace("allowed=('abs',","allowed=('chr','ord','abs',",1)


def open_packet(case,answer,identifier):
 if case['privacy']!='public' or case['public_synthetic'] is not True or case['task'] not in grade_open.FAMILIES:
  raise ValueError('Only public synthetic open answers may leave the device.')
 return {'id':identifier,'packet':factual_judge.enrich(grade_open_v2.preprocess(case,answer))}


def prepare(folder=FOLDER):
 folder=Path(folder)
 if folder.exists():raise FileExistsError('P3 grading plan already exists; no silent replacement.')
 technical=capture_report()
 if not technical['ready'] or technical['attempted']!=150 or technical['remaining'] or technical['quality_scored']:
  raise ValueError('Complete unchanged P3 capture required.')
 data=ROOT/'data/experiment/current/p3.cases.json'
 cases={c['id']:c for c in json.loads(data.read_text())['cases']}
 journal=ROOT/'data/experiment/post-P1/P3/capture-journal.jsonl'
 events=[e for e in capture.read_lines(journal) if e['event']=='result']
 packets=[];mapping=[];local=[]
 open_events=[e for e in events if cases[e['case_id']]['task'] in grade_open.FAMILIES]
 random.Random(4203).shuffle(open_events)
 for i,event in enumerate(open_events,1):
  case=cases[event['case_id']];answer=event['result']['response'];identifier=f'OPEN-{i:03d}'
  packets.append(open_packet(case,answer,identifier))
  mapping.append({'blind_id':identifier,'assignment_id':event['assignment_id'],'case_id':case['id'],
       'generator_slot':event['generator_slot'],'task':case['task'],'semantic_group':case['semantic_group'],
       'response_sha256':hashlib.sha256(answer.encode()).hexdigest()})
 for event in events:
  case=cases[event['case_id']]
  if case['task'] not in ('code','reasoning'):continue
  answer=event['result']['response']
  local.append({'assignment_id':event['assignment_id'],'generator_slot':event['generator_slot'],'case':case,
       'response':answer,'response_sha256':hashlib.sha256(answer.encode()).hexdigest()})
 controls=json.loads((quote_evidence.SOURCE/'controls.json').read_text())
 if len(packets)!=90 or len(local)!=60 or len(controls)!=12:raise ValueError('P3 populations differ.')
 config,p=parent.provider();payloads={phase:[{'key':f'{phase}-{i:03d}','id':row['id'],'text':parent.payload(row)}
   for i,row in enumerate(rows,1)] for phase,rows in [('CONTROL',controls),('P3',packets)]}
 for rows in payloads.values():
  for entry in rows:entry['sha256']=hashlib.sha256(entry['text'].encode()).hexdigest()
 needed=102*parent.CAP;before=reserved_eur(ROOT/'data/remote_budget.sqlite')
 if config.budget_eur is not None and before+needed>config.budget_eur:raise ValueError('Insufficient authorized project budget.')
 folder.mkdir(parents=True,exist_ok=False)
 for name,value in [('packets.json',packets),('mapping.json',mapping),('local-packets.json',local),('controls.json',controls),('payloads.json',payloads)]:capture.write_new(folder/name,value)
 (folder/'runner.py').write_text(runner_source())
 plan={'version':VERSION,'created_at':capture.now(),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
  'source_sha256':{s:cfg.sha(ROOT/s) for s in SOURCES},'config_sha256':cfg.sha(CONFIG_PATH),'provider':p.model_dump(mode='json'),
  'artifact_sha256':{n:cfg.sha(folder/n) for n in ('packets.json','mapping.json','local-packets.json','controls.json','payloads.json','runner.py')},
  'capture_journal_sha256':digest(journal),'P3_material_sha256':digest(data),'adjustment_sha256':technical['adjustment_sha256'],
  'original_control_sha256':cfg.sha(quote_evidence.SOURCE/'controls.json'),
  'maximum_calls':102,'control_calls':12,'P3_open_calls':90,'concurrency':2,
  'reservation_per_call_eur':str(parent.CAP),'maximum_additional_reservation_eur':str(needed),'reserved_before_eur':str(before),
  'new_generator_calls':0,'P3_selection_policy_changed':False,'human_reviews':0,
  'code_harness_control_runs':2,'generated_code_runs':30,
  'code_runner_amendment':'P3 runner additionally admits chr/ord, standard pure builtins needed for Caesar. Original P1 harness/results remain unchanged; all original P3 fixtures retained. Inherited unchanged from the P2 grading runner before inspection of P3 answers.',
  'controls':'Twelve fresh calls on reused engineering controls; v4 thresholds unchanged; explicit unscored null-clarity abstention parser inherited from P2. All controls precede P3 cloud grades.',
  'failure_policy':'One attempt per fixed ID; keep failures unknown, never selectively replay; unresolved or uncertain transport stops dispatch.',
  'local_assessor':'Codex-assisted inspection, not Maite/Arturo or independent human review. Exact model revision/sampling not observable.',
  'limitations':['Q_IA is uncalibrated AI assistance; controls are reused engineering regression.',
    'P3 grading plan is registered after capture and before these assessments. P2 parser and runner accommodations are inherited prospectively; no rubric, selector or threshold is changed.',
    'Reservation ceilings are not billed costs; measured AC energy and emissions remain unknown.',
    'P3 selection, references, bounds and original responses remain unchanged; this tool only assesses captured originals.']}
 capture.write_new(folder/'plan.json',plan)
 return {k:plan[k] for k in ('version','maximum_calls','maximum_additional_reservation_eur','human_reviews')}


def load(folder=FOLDER):
 folder=Path(folder);plan=json.loads((folder/'plan.json').read_text())
 if plan['version']!=VERSION or set(plan['source_sha256'])!=set(SOURCES):raise ValueError('Unknown grading plan.')
 for name,h in plan['source_sha256'].items():
  if cfg.sha(ROOT/name)!=h:raise ValueError('Frozen grading source changed: '+name)
 for name,h in plan['artifact_sha256'].items():
  if Path(name).name!=name or cfg.sha(folder/name)!=h:raise ValueError('Frozen grading artifact changed.')
 if cfg.sha(CONFIG_PATH)!=plan['config_sha256']:raise ValueError('Private provider configuration changed.')
 if digest(ROOT/'data/experiment/post-P1/P3/capture-journal.jsonl')!=plan['capture_journal_sha256']:raise ValueError('P3 answers changed.')
 if digest(ROOT/'data/experiment/current/p3.cases.json')!=plan['P3_material_sha256']:raise ValueError('P3 references changed.')
 gate=inspect_freeze()
 if not gate['ready'] or gate['adjustment_sha256']!=plan['adjustment_sha256']:raise ValueError('P3 freeze differs.')
 return plan


def assessments(folder,phase):
 return {key:value for e in capture.read_lines(Path(folder)/(phase.lower()+'-journal.jsonl')) if e['event']=='result'
  for key,value in e['result']['assessments'].items()}


def gate(folder=FOLDER):
 load(folder);folder=Path(folder);rows=json.loads((folder/'controls.json').read_text())
 group=json.loads((folder/'payloads.json').read_text())['CONTROL']
 if grade_open.pending([{'blind_id':r['key']} for r in group],capture.read_lines(folder/'control-journal.jsonl')):
  raise ValueError('Controls incomplete.')
 amended=mistral_quality.control_summary(rows,assessments(folder,'CONTROL'))
 strict={}
 byid={r['id']:r for r in rows};entries={r['key']:r['id'] for r in group}
 for event in capture.read_lines(folder/'control-journal.jsonl'):
  if event['event']=='result':
   key=entries[event['blind_id']];strict[key]=quote_evidence.assess(event['result']['response'],byid[key])
 return {**amended,'strict_control_summary':mistral_quality.control_summary(rows,strict)}


async def run(folder=FOLDER,phase='CONTROL',*,executor=execute_provider):
 if phase not in ('CONTROL','P3'):raise ValueError('Only controls and P3 grades allowed.')
 folder=Path(folder);plan=load(folder)
 if list(folder.glob('active-*.json')):raise ValueError('Unresolved prior attempt; no replay.')
 if phase=='P3' and not gate(folder)['passed']:raise ValueError('Control gate failed; no P3 judge calls.')
 config,p=parent.provider()
 if p.model_dump(mode='json')!=plan['provider']:raise ValueError('Judge identity changed.')
 group=json.loads((folder/'payloads.json').read_text())[phase]
 rows=json.loads((folder/('controls.json' if phase=='CONTROL' else 'packets.json')).read_text());byid={r['id']:r for r in rows}
 journal=folder/(phase.lower()+'-journal.jsonl')
 todo=grade_open.pending([{'blind_id':r['key']} for r in group],capture.read_lines(journal))
 pending={r['blind_id'] for r in todo};queue=[r for r in group if r['key'] in pending];stopped=False
 if config.budget_eur is not None and reserved_eur(ROOT/'data/remote_budget.sqlite')+len(queue)*parent.CAP>config.budget_eur:raise ValueError('Insufficient budget.')
 async def worker():
  nonlocal stopped
  while queue and not stopped:
   entry=queue.pop(0);key=entry['key'];row=byid[entry['id']]
   if hashlib.sha256(entry['text'].encode()).hexdigest()!=entry['sha256']:raise ValueError('Payload drift.')
   marker=folder/('active-'+key+'.json');decision={'id':'p3-judge-'+uuid4().hex,'trace':[],'selected':{'id':p.candidate_id}}
   capture.write_new(marker,{'key':key,'decision_id':decision['id'],'started_at':capture.now()})
   capture.append(journal,{'event':'started','blind_id':key,'created_at':capture.now()});raw=[]
   def preserve(data):
    safe=redact_thinking(data);raw.append(safe);capture.append(folder/'provider-replies.jsonl',{'key':key,'received_at':capture.now(),'payload':safe})
   try:
    request=parent.JudgeRequest(prompt=entry['text'],privacy='public',allow_remote=True,max_cost=float(parent.CAP),expected_format='json')
    answer,status=await executor(decision,request,config,p,ROOT/'data/remote_budget.sqlite',capture_payload=preserve)
   except BaseException:stopped=True;raise
   ex=decision['execution'];unknown=ex.get('outcome_unknown',False);integrity=len(raw)==1 and raw[0].get('model')==p.model
   result=grade_records.unrated(None,'provider_or_batch_failure');parse_error=None
   if status==200 and integrity:
    try:result=p2_abstention.assess(answer,row)
    except ValueError:parse_error='invalid_envelope_or_identity'
   capture.append(journal,{'event':'result','blind_id':key,'finished_at':capture.now(),'result':{
    'status':status,'execution':ex,'response':answer,'assessments':{row['id']:result},'outcome_unknown':unknown,'integrity_ok':integrity,'parse_error':parse_error}})
   print(key,status,'rated',int(result['Q_IA'] is not None),flush=True)
   if unknown or (raw and not integrity):stopped=True
   else:marker.unlink()
   if ex.get('reason')=='provider_http_error' or status not in (200,502):stopped=True
 with capture.capture_lock():outcomes=await asyncio.gather(*(worker() for _ in range(2)),return_exceptions=True)
 if any(isinstance(v,BaseException) for v in outcomes) or stopped:raise ValueError('Stopped; inspect journals/markers without replay.')
 return {'new_judge_calls':len(todo),'controls':gate(folder) if phase=='CONTROL' else None}


def check_code(folder=FOLDER):
 folder=Path(folder);load(folder);code_checks.verify_image()
 rows=[r for r in json.loads((folder/'local-packets.json').read_text()) if r['case']['task']=='code']
 controls=folder/'harness-controls.json'
 if not controls.exists():
  caesar={'function':'caesar','preserve_inputs':True,'float_abs_tolerance':1e-9,
    'fixtures':[{'args':[s,k],'expected':e} for s,k,e in [('ABC',1,'BCD'),('XYZ',3,'ABC'),('A',-1,'Z'),('',4,''),('a 7!',9,'a 7!'),('AZ',26,'AZ')]]}
  good="def caesar(text, k):\n    return ''.join(chr((ord(c)-65+k)%26+65) if 'A' <= c <= 'Z' else c for c in text)"
  bad="def caesar(text, k):\n    return text"
  with patch.object(code_checks,'RUNNER',folder/'runner.py'):
   positive=code_checks.evaluate_one(good,caesar);negative=code_checks.evaluate_one(bad,caesar)
  passed=positive['all_original_fixtures_passed'] and negative['executed'] and not negative['all_original_fixtures_passed']
  capture.write_new(controls,{'positive':positive,'negative':negative,'passed':passed,'trusted_control_runs':2})
 if json.loads(controls.read_text())['passed'] is not True:raise ValueError('Code harness controls failed.')
 journal=folder/'code-journal.jsonl';events=capture.read_lines(journal)
 started={e['assignment_id'] for e in events if e['event']=='started'}
 results={e['assignment_id'] for e in events if e['event']=='result'}
 if started!=results:raise ValueError('Interrupted code check; no replay.')
 for row in rows:
  key=row['assignment_id']
  if key in started:continue
  capture.append(journal,{'event':'started','assignment_id':key})
  with patch.object(code_checks,'RUNNER',folder/'runner.py'):
   value=code_checks.evaluate_one(row['response'],row['case']['code_tests'])
  capture.append(journal,{'event':'result','assignment_id':key,'result':value})
  print(key,value['fixtures_passed'],value['original_fixture_count'],value.get('error'),flush=True)
 return {'checked':len(rows),'new_generator_calls':0}


if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','controls','open','code','gate']);a=p.parse_args()
 if a.action=='prepare':result=prepare()
 elif a.action=='code':result=check_code()
 elif a.action=='gate':result=gate()
 else:result=asyncio.run(run(phase='CONTROL' if a.action=='controls' else 'P3'))
 print(json.dumps(result,ensure_ascii=False))
