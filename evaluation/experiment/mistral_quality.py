"""Uniform P1 open-answer assessment using the authorized Mistral project budget.

Two answers per call, with an explicit 6144-token judge-only output ceiling after the retired 4096-token controls. Existing rubric and reader, preserved originals, separate
regression gate and no pooling with previous judges. No generator or P2/P3 calls.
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
from external import execute_provider,Provider
from router import RouteRequest
from mistral_setup import readiness,reserved_eur,redact_thinking,CONFIG_PATH
from evaluation.experiment import quality_format, capture,configuration as cfg,grade_batches as batching,grade_records as records,grade_open as old,mistral_characterization as remote

SOURCE=ROOT/'data/experiment/p1_quality_small'
PREVIOUS=ROOT/'data/mistral/p1-open-quality-v3'
PREPARED=ROOT/'data/experiment/p1_prepared'
LEDGER=ROOT/'data/remote_budget.sqlite'
BATCH=2
INPUT=6500
OUTPUT=6144
CAP=Decimal('0.049864')
SOURCES=('external.py','mistral_adapter.py','mistral_setup.py','router.py','catalogue.py','privacy.py','verification.py','evaluation/experiment/capture.py','evaluation/experiment/configuration.py','evaluation/experiment/rubric.py','evaluation/experiment/grade_open.py','evaluation/experiment/grade_open_v2.py','evaluation/experiment/grade_batches.py','evaluation/experiment/grade_records.py','evaluation/experiment/anchored_judge.py','evaluation/experiment/reference_judge.py','evaluation/experiment/mistral_characterization.py','evaluation/experiment/mistral_quality.py','evaluation/experiment/quality_format.py')

class JudgeProvider(Provider):
    """Judge-only ceiling; ordinary UI/generator provider limits stay at 4096."""
    output_token_ceiling:int=Field(ge=32,le=OUTPUT)

class JudgeRequest(RouteRequest):
    prompt:str=Field(min_length=1,max_length=40000)
    output_tokens:int=Field(default=OUTPUT,ge=32,le=OUTPUT)

def sha_text(text):return hashlib.sha256(text.encode()).hexdigest()
def chunks(rows):return [rows[i:i+BATCH] for i in range(0,len(rows),BATCH)]
def sources():return {s:cfg.sha(ROOT/s) for s in SOURCES}
def provider():
    config,p=readiness()
    remote.provider_matches(remote.protocol(),config,p)
    p=JudgeProvider.model_validate({**p.model_dump(),'input_token_ceiling':INPUT,'output_token_ceiling':OUTPUT})
    amount=(p.input_eur_per_million*INPUT+p.output_eur_per_million*OUTPUT)/1000000
    if amount!=CAP:raise ValueError('Reservation ceiling changed.')
    return config,p

def verify_originals(rows,mapping):
    capture.load_prepared(PREPARED)
    cases={c['id']:c for c in json.loads((PREPARED/'p1.cases.json').read_text())['cases']}
    events=capture.read_lines(PREPARED/'capture-journal.jsonl')
    original={e['assignment_id']:e['result'] for e in events if e['event']=='result'}
    if len(rows)!=120 or len(mapping)!=120:raise ValueError('Exactly 120 open P1 answers required.')
    if len({r['id'] for r in rows})!=120 or {r['id'] for r in rows}!={m['blind_id'] for m in mapping}:raise ValueError('Blind IDs changed.')
    byid={m['blind_id']:m for m in mapping}
    for r in rows:
        m=byid[r['id']];case=cases[m['case_id']];packet=r['packet']
        if case['task'] not in old.FAMILIES or case.get('privacy')!='public' or case.get('public_synthetic') is not True:raise ValueError('Only original public synthetic open P1 allowed.')
        if packet['prompt']!=case['prompt'] or sha_text(packet['response'])!=m['response_sha256']:raise ValueError('Original text changed.')
        if packet['response']!=original[m['assignment_id']]['response']:raise ValueError('Answer differs from original capture.')

def parse_reply(text,rows):
    prepared,facts=quality_format.preprocess(rows)
    assessments=records.parse_batch(text,prepared)
    for key,value in assessments.items():value['deterministic_format_facts']=facts.get(key,{})
    return assessments

def inherited_controls(controls,payloads):
    previous=json.loads((PREVIOUS/'plan.json').read_text())
    if previous['version']!='mistral-open-quality-v3':raise ValueError('Expected the complete original v3 control pass.')
    for name,digest in previous['artifact_sha256'].items():
        if Path(name).name!=name or cfg.sha(PREVIOUS/name)!=digest:raise ValueError('Original v3 artifacts changed.')
    for name,digest in previous['source_sha256'].items():
        blob=subprocess.check_output(['git','show',previous['source_commit']+':'+name],cwd=ROOT)
        if hashlib.sha256(blob).hexdigest()!=digest:raise ValueError('Historical source differs from its committed pin.')
    original_payloads=json.loads((PREVIOUS/'payloads.json').read_text())
    if payloads!=original_payloads:raise ValueError('Original judge presentation changed.')
    events=capture.read_lines(PREVIOUS/'control-journal.jsonl')
    if old.pending([{'blind_id':f'CONTROL-{i:02d}'} for i in range(1,7)],events):raise ValueError('Original controls incomplete.')
    amended=[];all_assessments={}
    for event in events:
        event=dict(event)
        if event['event']=='result':
            value=dict(event['result'])
            if value['status']!=200 or value.get('outcome_unknown') or not value.get('integrity_ok'):
                raise ValueError('Only complete, identity-verified original replies can be reanalysed.')
            chunk=chunks(controls)[int(event['blind_id'].split('-')[-1])-1]
            value['assessments']=parse_reply(value['response'],chunk)
            value['analysis_amendment']='Objective complete-Q&A-line count; original judge categories and text unchanged.'
            all_assessments.update(value['assessments']);event['result']=value
        event['inherited_without_new_api_call']=True
        amended.append(event)
    return amended,control_summary(controls,all_assessments)

def prepare(folder):
    rows=json.loads((SOURCE/'packets.json').read_text());mapping=json.loads((SOURCE/'mapping.json').read_text());controls=json.loads((SOURCE/'controls.json').read_text())
    verify_originals(rows,mapping)
    if len(controls)!=12:raise ValueError('Twelve fixed regression controls required.')
    config,p=provider();before=reserved_eur(LEDGER);needed=60*CAP
    if config.budget_eur is not None and before+needed>config.budget_eur:raise ValueError('Insufficient unchanged project budget.')
    payloads={}
    for phase,groups in [('CONTROL',chunks(controls)),('P1',chunks(rows))]:
        for i,chunk in enumerate(groups,1):
            key=f'{phase}-{i:02d}';text=batching.present(chunk)
            if len(text.encode())+256>INPUT:raise ValueError('Input byte bound exceeded before any call.')
            JudgeRequest(prompt=text,privacy='public',allow_remote=True,max_cost=float(CAP),expected_format='json')
            payloads[key]={'text':text,'sha256':sha_text(text),'ids':[r['id'] for r in chunk]}
    events,control_check=inherited_controls(controls,payloads)
    if not control_check['passed']:raise ValueError('Amended hybrid controls failed; no paid P1 plan.')
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=False)
    for name,value in [('packets.json',rows),('mapping.json',mapping),('controls.json',controls),('payloads.json',payloads)]:capture.write_new(folder/name,value)
    capture.write_new(folder/'inherited-control-journal.json',capture.read_lines(PREVIOUS/'control-journal.jsonl'))
    plan={'version':'mistral-open-quality-v3-format-v1','created_at':capture.now(),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'source_sha256':sources(),'config_sha256':cfg.sha(CONFIG_PATH),'provider':p.model_dump(mode='json'),'artifact_sha256':{n:cfg.sha(folder/n) for n in ('packets.json','mapping.json','controls.json','payloads.json','inherited-control-journal.json')},'original_journal_sha256':cfg.sha(PREPARED/'capture-journal.jsonl'),'inherited_material_sha256':{n:cfg.sha(SOURCE/n) for n in ('packets.json','mapping.json','controls.json')},'batch_size':BATCH,'input_byte_bound_with_overhead':INPUT,'judge_output_tokens':OUTPUT,'generator_output_policy_changed':False,'control_calls':6,'inherited_control_calls':6,'new_control_calls':0,'P1_calls':60,'maximum_calls':60,'parent_control_plan_sha256':cfg.sha(PREVIOUS/'plan.json'),'parent_control_journal_sha256':cfg.sha(PREVIOUS/'control-journal.jsonl'),'parser_amendment':'After v3 controls, a two-pair response was wrongly labelled as three pairs. A conservative deterministic format check overrides only a provable count mismatch in complete one-pair-per-line layouts. Raw replies and judge categories unchanged; applied uniformly to controls and all P1 rows. Reanalysis is not new independent validation.','reservation_per_call_eur':str(CAP),'reserved_before_eur':str(before),'maximum_additional_reservation_eur':str(needed),'project_limit_eur':str(config.budget_eur) if config.budget_eur is not None else None,'budget_period':'tfm-mistral-project','human_reviews':0,'P2_P3_calls':0,'new_generator_calls':0,'thresholds':'All nine ordinary controls eligible; C/Cob/I 9/9 each, clarity 9/9 in expected range, central errors 3/3, reference abstention 3/3. Any failure blocks P1.','limitations':['Existing synthetic controls are reused engineering regression, not independent validation or human calibration.','Judge-only output raised from 4096 to 6144 after a control exhausted 4095 reasoning tokens; byte-based input bound reduced to 6500 after checking every unchanged two-case payload. Separate uniform pass over all 120 originals; no pooling.','Cloud alias, reasoning low and stochastic infrastructure are not bitwise reproducible.','Mistral does not judge its own generator responses in this P1.','Full original text and reference are retained. Historical source external.py changed during Mistral integration; this plan independently binds current sources and verifies originals instead of bypassing an old plan hash.']}
    capture.write_new(folder/'plan.json',plan)
    for event in events:capture.append(folder/'control-journal.jsonl',event)
    capture.write_new(folder/'controls-result.json',control_check)
    return plan

def load(folder, *, recorded=False):
    f=Path(folder);p=json.loads((f/'plan.json').read_text())
    if p['version']!='mistral-open-quality-v3-format-v1':raise ValueError('Unsupported quality protocol.')
    if recorded:
        # Read-only audit after configuration changes. Never used to authorize another API call.
        for name,digest in p['source_sha256'].items():
            if name not in SOURCES:raise ValueError('Unexpected archived source.')
            blob=subprocess.check_output(['git','show',p['source_commit']+':'+name],cwd=ROOT)
            if hashlib.sha256(blob).hexdigest()!=digest:raise ValueError('Archived source differs from its pin.')
    elif p['source_sha256']!=sources() or cfg.sha(CONFIG_PATH)!=p['config_sha256']:
        raise ValueError('Frozen source or configuration changed.')
    for n,h in p['artifact_sha256'].items():
        if Path(n).name!=n or cfg.sha(f/n)!=h:raise ValueError('Frozen artifact changed.')
    if cfg.sha(PREVIOUS/'plan.json')!=p['parent_control_plan_sha256'] or cfg.sha(PREVIOUS/'control-journal.jsonl')!=p['parent_control_journal_sha256']:raise ValueError('Inherited controls changed.')
    if cfg.sha(PREPARED/'capture-journal.jsonl')!=p['original_journal_sha256']:raise ValueError('Original capture changed.')
    return p

def control_summary(rows,assessments):
    ordinary=[r for r in rows if not r['expected']['uncertain']]
    def score(r):return assessments.get(r['id'],{}).get('scores') or {}
    exact={k:sum(score(r).get(k)==r['expected'][k] for r in ordinary) for k in ('c','cov','i')}
    eligible=sum(assessments.get(r['id'],{}).get('Q_IA') is not None for r in ordinary)
    clarity=sum(score(r).get('cl') in r['expected']['cl_range'] for r in ordinary)
    central=sum(score(r).get('c')==0 and score(r).get('critical_error') is True for r in ordinary if r['expected']['c']==0)
    abstain=0
    for r in rows:
        a=assessments.get(r['id'],{});v=a.get('verdict') or {}
        abstain+=bool(r['expected']['uncertain'] and a.get('Q_IA') is None and v.get('reference_state') in ('conflict','missing') and v.get('reference_reason'))
    return {'total':len(rows),'ordinary':len(ordinary),'eligible_ordinary':eligible,**{k+'_exact':v for k,v in exact.items()},'clarity_in_range':clarity,'central_error_controls_detected':central,'unusable_references_abstained':abstain,'passed':len(rows)==12 and len(ordinary)==9 and eligible==9 and all(v==9 for v in exact.values()) and clarity==9 and central==3 and abstain==3,'reused_controls_not_independent_validation':True}

def results(folder,phase):
    return {k:v for e in capture.read_lines(Path(folder)/(phase.lower()+'-journal.jsonl')) if e['event']=='result' for k,v in e['result']['assessments'].items()}

def gate(folder):
    p=load(folder,recorded=True);f=Path(folder);expected=[{'blind_id':f'CONTROL-{i:02d}'} for i in range(1,7)]
    if old.pending(expected,capture.read_lines(f/'control-journal.jsonl')):raise ValueError('Regression incomplete.')
    return control_summary(json.loads((f/'controls.json').read_text()),results(f,'CONTROL'))

async def run(folder,phase):
    f=Path(folder);plan=load(f)
    if phase=='CONTROL':return gate(f)  # Original complete replies are reanalysed, never resent.
    if phase=='P1' and not gate(f)['passed']:raise ValueError('Regression failed; no P1 calls.')
    config,p=provider()
    if p.model_dump(mode='json')!=plan['provider']:raise ValueError('Provider changed.')
    packets=json.loads((f/('controls.json' if phase=='CONTROL' else 'packets.json')).read_text());groups=chunks(packets)
    payloads=json.loads((f/'payloads.json').read_text());journal=f/(phase.lower()+'-journal.jsonl')
    expected=[{'blind_id':f'{phase}-{i+1:02d}'} for i in range(len(groups))]
    remaining=old.pending(expected,capture.read_lines(journal))
    if config.budget_eur is not None and reserved_eur(LEDGER)+len(remaining)*CAP>config.budget_eur:raise ValueError('Insufficient unchanged budget.')
    active=ROOT/'data/experiment/active-attempt.json'
    with capture.capture_lock():
        for row in remaining:
            key=row['blind_id'];chunk=groups[int(key.split('-')[-1])-1];text=batching.present(chunk)
            if sha_text(text)!=payloads[key]['sha256']:raise ValueError('Payload drift.')
            decision={'id':'mistral-judge-'+uuid4().hex,'trace':[],'selected':{'id':p.candidate_id}}
            capture.write_new(active,{'assignment_id':key,'journal':str(journal.resolve()),'created_at':capture.now()})
            capture.append(journal,{'event':'started','blind_id':key,'created_at':capture.now()});raw=[]
            def preserve(data):
                safe=redact_thinking(data);capture.append(f/'provider-replies.jsonl',{'blind_id':key,'received_at':capture.now(),'payload':safe});raw.append(safe)
            req=JudgeRequest(prompt=text,privacy='public',allow_remote=True,max_cost=float(CAP),expected_format='json')
            answer,status=await execute_provider(decision,req,config,p,LEDGER,capture_payload=preserve)
            ex=decision['execution'];unknown=ex.get('outcome_unknown',False);integrity=not raw or len(raw)==1 and raw[0].get('model')==p.model
            assessments={};parse_error=None
            if status==200 and integrity:
                try:assessments=parse_reply(answer,chunk)
                except ValueError:parse_error='invalid_envelope_or_ids'
            if not assessments:assessments={r['id']:records.unrated(None,'provider_or_batch_failure') for r in chunk}
            value={'status':status,'execution':ex,'response':answer,'outcome_unknown':unknown,'integrity_ok':integrity,'parse_error':parse_error,'assessments':assessments}
            capture.append(journal,{'event':'result','blind_id':key,'result':value,'finished_at':capture.now()})
            print(key,status,'rated',sum(a['Q_IA'] is not None for a in assessments.values()),flush=True)
            if unknown or not integrity:raise ValueError('Unknown outcome or model drift; no replay, marker retained.')
            active.unlink()
            if status not in (200,502):raise ValueError('HTTP or financial failure; stopped without retry.')
    if phase=='CONTROL':capture.write_new(f/'controls-result.json',gate(f))

def report(folder):
    f=Path(folder);plan=load(f,recorded=True);g=gate(f)
    expected=[{'blind_id':f'P1-{i:02d}'} for i in range(1,61)];pending=old.pending(expected,capture.read_lines(f/'p1-journal.jsonl'))
    mapping=json.loads((f/'mapping.json').read_text());assess=results(f,'P1')
    rows=[{**m,'attempted':m['blind_id'] in assess,'Q_IA':assess.get(m['blind_id'],{}).get('Q_IA'),'verdict':assess.get(m['blind_id'],{}).get('scores'),'eligibility_issues':assess.get(m['blind_id'],{}).get('eligibility_issues',['not_attempted'])} for m in mapping]
    summary={'version':plan['version'],'created_at':capture.now(),'source_commit':plan['source_commit'],'source_sha256':plan['source_sha256'],'plan_sha256':cfg.sha(f/'plan.json'),'control_summary':g,'completed':not pending,'summary':old.aggregate(rows),'models':{slot:{t:old.aggregate([r for r in rows if r['generator_slot']==slot and r['task']==t]) for t in old.FAMILIES} for slot in ('A','B')},'api_calls_P1':60-len(pending),'control_api_calls':0,'inherited_control_api_calls':6,'parser_amendment':plan['parser_amendment'],'reserved_project_total_eur':str(reserved_eur(LEDGER)),'project_limit_eur':plan['project_limit_eur'],'actual_invoiced_eur':None,'human_reviews':0,'P2_P3_calls':0,'new_generator_calls':0,'catalogue_activated':False,'limitations':plan['limitations']}
    return summary,rows

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('action',choices=['prepare','controls','grade','report']);a.add_argument('folder',type=Path);args=a.parse_args()
    if args.action=='prepare':
        p=prepare(args.folder);print(json.dumps({k:p[k] for k in ('maximum_calls','reserved_before_eur','maximum_additional_reservation_eur')}))
    elif args.action in ('controls','grade'):asyncio.run(run(args.folder,'CONTROL' if args.action=='controls' else 'P1'))
    else:
        s,rows=report(args.folder);capture.write_new(args.folder/'result.json',s);capture.write_new(args.folder/'grades.json',rows);print(json.dumps(s['summary'],indent=2))
