"""One fixed, single-answer Mistral pass over all 120 original open P1 answers.

No replay or mixing with prior judges. Two concurrent requests, one durable marker
per attempt, raw thinking redacted, strict control gate before any P1 assessment.
"""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from decimal import Decimal
from uuid import uuid4
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from pydantic import Field
from external import Provider,ExternalConfig,execute_provider
from router import RouteRequest
from mistral_setup import readiness,reserved_eur,redact_thinking,CONFIG_PATH
from evaluation.experiment import capture,configuration as cfg,grade_batches,grade_records,grade_open,mistral_quality,quality_format

VERSION='mistral-open-quality-v4-single-v1'
PARENT=ROOT/'data/mistral/p1-open-quality-v3-format-v1'
INPUT=6500
OUTPUT=16384
TIMEOUT=240
WORKERS=2
CAP=Decimal('0.111304')
SOURCES=tuple(dict.fromkeys((*mistral_quality.SOURCES,'evaluation/experiment/p1_single_judge.py')))

class JudgeProvider(Provider):
 output_token_ceiling:int=Field(ge=32,le=OUTPUT)
class JudgeConfig(ExternalConfig):
 timeout_seconds:float=Field(default=TIMEOUT,gt=0,le=TIMEOUT)
class JudgeRequest(RouteRequest):
 prompt:str=Field(min_length=1,max_length=40000)
 output_tokens:int=Field(default=OUTPUT,ge=32,le=OUTPUT)

def provider():
 config,p=readiness()
 p=JudgeProvider.model_validate({**p.model_dump(),'input_token_ceiling':INPUT,'output_token_ceiling':OUTPUT})
 config=JudgeConfig.model_validate({**config.model_dump(),'timeout_seconds':TIMEOUT})
 if p.model!='mistral-large-4-0' or p.reasoning_effort!='low' or p.temperature!=0 or not p.json_mode or p.protocol!='mistral_chat':raise ValueError('Frozen judge identity/options required.')
 if (p.input_eur_per_million*INPUT+p.output_eur_per_million*OUTPUT)/1000000!=CAP:raise ValueError('Reservation rates changed.')
 return config,p

def sources():return {s:cfg.sha(ROOT/s) for s in SOURCES}
def payload(row):
 text=grade_batches.present([row])+'\nUna sola fila. Copia cada cita de error como una subcadena literal exacta de response; no reformules citas. No incluyas razonamiento libre en la respuesta final.'
 if len(text.encode())+256>INPUT:raise ValueError('Input bound exceeded before any API call.')
 return text

def parse(text,row):
 prepared,facts=quality_format.preprocess([row]);result=grade_records.parse_batch(text,prepared)
 result[row['id']]['deterministic_format_facts']=facts.get(row['id'],{})
 return result

def prepare(folder):
 rows=json.loads((PARENT/'packets.json').read_text());mapping=json.loads((PARENT/'mapping.json').read_text())
 original_controls=json.loads((PARENT/'controls.json').read_text())
 mistral_quality.verify_originals(rows,mapping)
 # Control IDs are opaque; expected answers remain outside every API payload.
 controls=[{**r,'id':f'CHECK-{i:03d}'} for i,r in enumerate(original_controls,1)]
 if len(rows)!=120 or len(controls)!=12:raise ValueError('Expected 120 original answers and twelve controls.')
 config,p=provider();before=reserved_eur(ROOT/'data/remote_budget.sqlite');needed=132*CAP
 if config.budget_eur is not None and before+needed>config.budget_eur:raise ValueError('Insufficient authorized project budget.')
 payloads={phase:[{'key':f'{phase}-{i:03d}','id':r['id'],'text':payload(r)} for i,r in enumerate(group,1)] for phase,group in [('CONTROL',controls),('P1',rows)]}
 for group in payloads.values():
  for entry in group:entry['sha256']=hashlib.sha256(entry['text'].encode()).hexdigest()
 folder=Path(folder);folder.mkdir(parents=True,exist_ok=False)
 for name,value in [('packets.json',rows),('mapping.json',mapping),('controls.json',controls),('payloads.json',payloads)]:capture.write_new(folder/name,value)
 plan={'version':VERSION,'created_at':capture.now(),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
       'source_sha256':sources(),'config_sha256':cfg.sha(CONFIG_PATH),'provider':p.model_dump(mode='json'),
       'artifact_sha256':{n:cfg.sha(folder/n) for n in ('packets.json','mapping.json','controls.json','payloads.json')},
       'original_journal_sha256':cfg.sha(mistral_quality.PREPARED/'capture-journal.jsonl'),
       'parent_plan_sha256':cfg.sha(PARENT/'plan.json'),'parent_grades_sha256':cfg.sha(PARENT/'grades.json'),
       'control_calls':12,'P1_calls':120,'maximum_calls':132,'batch_size':1,'concurrency':WORKERS,
       'judge_input_byte_bound_with_overhead':INPUT,'judge_output_tokens':OUTPUT,'judge_timeout_seconds':TIMEOUT,
       'reservation_per_call_eur':str(CAP),'maximum_additional_reservation_eur':str(needed),'reserved_before_eur':str(before),
       'project_limit_eur':str(config.budget_eur) if config.budget_eur is not None else None,'budget_period':config.budget_period,
       'generator_output_policy_changed':False,'new_generator_calls':0,'P2_P3_calls':0,'human_reviews':0,
       'thresholds':'All nine ordinary controls eligible; C/Cob/I 9/9 each, clarity 9/9 in original range, central errors 3/3, reference abstention 3/3. Any failure blocks P1.',
       'amendment':'After v3 had eight truncated two-answer batches and one invalid quote, assess ALL 120 originals anew, one answer per request. Judge-only output/timeout expanded; final quotes must remain literal. Rubric, facts and thresholds unchanged. Control IDs opaque. No selection by previous score or pooling of passes.',
       'failure_policy':'One attempt per fixed ID. Known terminal invalid results stay unknown. Unknown outcome/model drift stops new dispatch; already in-flight requests are journalled. Durable markers block replay.',
       'limitations':['Controls are reused engineering regression, not independent validation or human calibration.','Protocol chosen after prior P1 exposure; not confirmatory held-out evidence.','Cloud model alias and infrastructure are not bitwise reproducible.','Reservation ceilings are not observed vendor prices or invoiced costs.'],
       'documentation':['https://docs.mistral.ai/inference/conversations/reasoning','https://docs.mistral.ai/api/endpoint/chat','https://docs.mistral.ai/models/mistral-large-4-0']}
 capture.write_new(folder/'plan.json',plan);return plan

def load(folder,*,recorded=False):
 folder=Path(folder);p=json.loads((folder/'plan.json').read_text())
 if p['version']!=VERSION or set(p['source_sha256'])!=set(SOURCES):raise ValueError('Unsupported protocol/source scope.')
 if recorded:
  for name,h in p['source_sha256'].items():
   blob=subprocess.check_output(['git','show',p['source_commit']+':'+name],cwd=ROOT)
   if hashlib.sha256(blob).hexdigest()!=h:raise ValueError('Archived source mismatch.')
 elif p['source_sha256']!=sources() or cfg.sha(CONFIG_PATH)!=p['config_sha256']:raise ValueError('Frozen source/configuration changed.')
 for name,h in p['artifact_sha256'].items():
  if Path(name).name!=name or cfg.sha(folder/name)!=h:raise ValueError('Frozen artifact changed.')
 if cfg.sha(PARENT/'plan.json')!=p['parent_plan_sha256'] or cfg.sha(PARENT/'grades.json')!=p['parent_grades_sha256']:raise ValueError('Parent evidence changed.')
 if cfg.sha(mistral_quality.PREPARED/'capture-journal.jsonl')!=p['original_journal_sha256']:raise ValueError('Original answers changed.')
 return p

def assessments(folder,phase):
 return {k:v for e in capture.read_lines(Path(folder)/(phase.lower()+'-journal.jsonl')) if e['event']=='result' for k,v in e['result']['assessments'].items()}

def gate(folder):
 load(folder,recorded=True);folder=Path(folder);expected=json.loads((folder/'payloads.json').read_text())['CONTROL']
 if grade_open.pending([{'blind_id':r['key']} for r in expected],capture.read_lines(folder/'control-journal.jsonl')):raise ValueError('Controls incomplete.')
 return mistral_quality.control_summary(json.loads((folder/'controls.json').read_text()),assessments(folder,'CONTROL'))

async def run(folder,phase,*,executor=execute_provider):
 if phase not in ('CONTROL','P1'):raise ValueError('Invalid phase.')
 folder=Path(folder);plan=load(folder)
 if list(folder.glob('active-*.json')):raise ValueError('Unresolved prior attempt; no replay.')
 if phase=='P1' and not gate(folder)['passed']:raise ValueError('Control gate failed; no P1 calls.')
 config,p=provider()
 if p.model_dump(mode='json')!=plan['provider']:raise ValueError('Judge changed.')
 group=json.loads((folder/'payloads.json').read_text())[phase]
 rows=json.loads((folder/('controls.json' if phase=='CONTROL' else 'packets.json')).read_text());byid={r['id']:r for r in rows}
 journal=folder/(phase.lower()+'-journal.jsonl');events=capture.read_lines(journal)
 todo=grade_open.pending([{'blind_id':r['key']} for r in group],events)
 pending={r['blind_id'] for r in todo};queue=[r for r in group if r['key'] in pending]
 if config.budget_eur is not None and reserved_eur(ROOT/'data/remote_budget.sqlite')+len(queue)*CAP>config.budget_eur:raise ValueError('Insufficient budget.')
 stopped=False
 async def worker():
  nonlocal stopped
  while queue and not stopped:
   entry=queue.pop(0);key=entry['key'];row=byid[entry['id']]
   if hashlib.sha256(entry['text'].encode()).hexdigest()!=entry['sha256']:raise ValueError('Payload drift.')
   marker=folder/('active-'+key+'.json');decision={'id':'judge4-'+uuid4().hex,'trace':[],'selected':{'id':p.candidate_id}}
   capture.write_new(marker,{'key':key,'decision_id':decision['id'],'started_at':capture.now()})
   capture.append(journal,{'event':'started','blind_id':key,'created_at':capture.now()});raw=[]
   def preserve(data):
    safe=redact_thinking(data);raw.append(safe);capture.append(folder/'provider-replies.jsonl',{'key':key,'received_at':capture.now(),'payload':safe})
   try:
    request=JudgeRequest(prompt=entry['text'],privacy='public',allow_remote=True,max_cost=float(CAP),expected_format='json')
    answer,status=await executor(decision,request,config,p,ROOT/'data/remote_budget.sqlite',capture_payload=preserve)
   except BaseException:
    stopped=True;raise
   ex=decision['execution'];unknown=ex.get('outcome_unknown',False)
   integrity=len(raw)==1 and raw[0].get('model')==p.model
   result={row['id']:grade_records.unrated(None,'provider_or_batch_failure')};parse_error=None
   if status==200 and integrity:
    try:result=parse(answer,row)
    except ValueError:parse_error='invalid_envelope_or_identity'
   capture.append(journal,{'event':'result','blind_id':key,'finished_at':capture.now(),'result':{'status':status,'execution':ex,'response':answer,'assessments':result,'outcome_unknown':unknown,'integrity_ok':integrity,'parse_error':parse_error}})
   print(key,status,'rated',sum(v['Q_IA'] is not None for v in result.values()),flush=True)
   if unknown or (raw and not integrity):stopped=True
   else:marker.unlink()
   if ex.get('reason')=='provider_http_error' or status not in (200,502):stopped=True
 with capture.capture_lock():
  outcomes=await asyncio.gather(*(worker() for _ in range(WORKERS)),return_exceptions=True)
 if any(isinstance(v,BaseException) for v in outcomes) or stopped:raise ValueError('Stopped; inspect journals/markers without replay.')
 if phase=='CONTROL' and not (folder/'controls-result.json').exists():capture.write_new(folder/'controls-result.json',gate(folder))
 return len(todo)

def report(folder):
 folder=Path(folder);plan=load(folder,recorded=True);controls=gate(folder)
 group=json.loads((folder/'payloads.json').read_text())['P1'];events=capture.read_lines(folder/'p1-journal.jsonl')
 pending=grade_open.pending([{'blind_id':r['key']} for r in group],events);scores=assessments(folder,'P1');mapping=json.loads((folder/'mapping.json').read_text())
 rows=[{**m,'attempted':m['blind_id'] in scores,'Q_IA':scores.get(m['blind_id'],{}).get('Q_IA'),'verdict':scores.get(m['blind_id'],{}).get('scores'),'eligibility_issues':scores.get(m['blind_id'],{}).get('eligibility_issues',['not_attempted'])} for m in mapping]
 result={'version':VERSION,'created_at':capture.now(),'source_commit':plan['source_commit'],'source_sha256':plan['source_sha256'],'plan_sha256':cfg.sha(folder/'plan.json'),'control_summary':controls,'completed':not pending,'summary':grade_open.aggregate(rows),'models':{slot:{t:grade_open.aggregate([r for r in rows if r['generator_slot']==slot and r['task']==t]) for t in grade_open.FAMILIES} for slot in ('A','B')},'api_calls_P1':len(group)-len(pending),'control_api_calls':12,'reserved_project_total_eur':str(reserved_eur(ROOT/'data/remote_budget.sqlite')),'project_limit_eur':plan['project_limit_eur'],'human_reviews':0,'new_generator_calls':0,'P2_P3_calls':0,'catalogue_activated':False,'limitations':plan['limitations']}
 return result,rows

async def main(action,folder):
 if action=='prepare':return prepare(folder)
 if action in ('controls','all'):await run(folder,'CONTROL')
 if action=='all' and not gate(folder)['passed']:return {'control_summary':gate(folder),'P1_started':False}
 if action in ('grade','all'):await run(folder,'P1')
 if action in ('grade','all','report'):
  result,rows=report(folder)
  capture.write_new(Path(folder)/'result.json',result);capture.write_new(Path(folder)/'grades.json',rows)
  return result
 return gate(folder)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','controls','grade','all','report']);p.add_argument('folder',type=Path);a=p.parse_args()
 r=asyncio.run(main(a.action,a.folder));print(json.dumps({k:r[k] for k in ('version','control_summary','summary','maximum_calls') if k in r},ensure_ascii=False))
