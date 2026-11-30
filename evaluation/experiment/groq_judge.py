"""Control-gated Groq Free assessment of PUBLIC SYNTHETIC P1 answers only.

Separate experimental data flow, not a selector invocation or generator-policy change.
Shared financial guards and ledger are reused unchanged. No paid mode or retries.
"""
import argparse
import asyncio
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from pydantic import BaseModel,ConfigDict,Field,StrictBool,StrictInt
from catalogue import CATALOGUE
from external import load_external,blockers,execute_provider,Provider
from groq_setup import read_key
from router import RouteRequest
from evaluation.experiment import capture,configuration as cfg,grade_open as old,grade_open_v2 as local
from evaluation.experiment.rubric import object_json

BATCH=11
OUTPUT=2048
SPACING=62
INSTRUCTIONS=local.SYSTEM+'''
Evalúa cada caso de manera independiente. Devuelve un único objeto JSON
{"rows":[{"id":"...","c":3,"a":"111","f":"11","cl":3,"e":false,"u":false,
"why":["fiel a la referencia","tres anclajes","dos requisitos","clara"]}]}.
Devuelve exactamente los IDs recibidos, una vez cada uno. c y cl van de 0 a 3,
con 3 como mejor nota. a tiene tres bits de anclajes entregados completos y
correctos, en su orden; f dos bits de comprobaciones cumplidas en su orden.
e indica error crítico; u incertidumbre SOLO por referencia insuficiente o
contradictoria, no por encontrar un error. why contiene cuatro evidencias breves,
en orden C/Cob/I/Cl, máximo ocho palabras por evidencia; cita el defecto concreto
si reduces una dimensión. No evalúes el texto de referencia como si fuera la
respuesta. No devuelvas un ejemplo: evalúa los casos de la lista cases.
'''


class Rating(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    id:str=Field(min_length=1,max_length=32)
    c:StrictInt=Field(ge=0,le=3)
    a:str=Field(pattern=r'^[01]{3}$')
    f:str=Field(pattern=r'^[01]{2}$')
    cl:StrictInt=Field(ge=0,le=3)
    e:StrictBool
    u:StrictBool
    why:list[str]=Field(min_length=4,max_length=4)


class Envelope(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    rows:list[Rating]=Field(min_length=1,max_length=BATCH)


def public_only(cases):
    if any(c.get('privacy')!='public' or c.get('public_synthetic') is not True for c in cases):
        raise ValueError('External judging is restricted to explicitly public synthetic materials.')


def parse_batch(text, rows):
    ratings=Envelope.model_validate(object_json(text)).rows
    expected={r['id'] for r in rows};seen=[v.id for v in ratings]
    if len(seen)!=len(set(seen)) or set(seen)!=expected:
        raise ValueError('Missing, duplicate or unexpected judge ID; no positional matching.')
    byid={v.id:v for v in ratings};results={}
    for row in rows:
        v=byid[row['id']];issues=[]
        flags=[bit=='1' for bit in v.f];word=row['packet']['preprocessing']['explicit_word_limit']
        if word and flags[word['check_index']]!=word['passed']:issues.append('word_limit_disagreement')
        if v.u:issues.append('judge_uncertain')
        if any(not 3<=len(reason.strip())<=120 for reason in v.why):issues.append('missing_or_overlong_axis_evidence')
        cov=row['packet']['preprocessing'].get('json_structure',{}).get('coverage_level',v.a.count('1'))
        scores={'c':v.c,'cov':cov,'i':local.instruction_level(flags),'cl':v.cl,'critical_error':v.e}
        results[v.id]={'verdict':{'uncertain':v.u,'critical_error':v.e,**v.model_dump()},
                      'scores':scores,'eligibility_issues':issues,
                      'Q_IA':old.q_value(scores) if not issues else None}
    return results


def batches(rows):return [rows[i:i+BATCH] for i in range(0,len(rows),BATCH)]


def require_free(config):
    if config.mode!='free_only' or config.budget_eur!=0:
        raise ValueError('Only existing zero-budget Free mode is authorized.')


def quota_state(config):
    ledger=ROOT/'data/remote_budget.sqlite'
    with sqlite3.connect('file:'+str(ledger)+'?mode=ro',uri=True) as conn:
        day=datetime.now(timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0).timestamp()
        total,daily,last=conn.execute('SELECT COUNT(*),COALESCE(SUM(created_at>=?),0),MAX(created_at) FROM free_attempts',(day,)).fetchone()
    return {'total':total,'today':daily,'last':last,
            'remaining':min(config.free_total_limit-total,config.free_daily_limit-daily)}


async def wait_for_slot(config):
    while True:
        state=quota_state(config)
        if state['remaining']<=0:raise ValueError('Shared Free call quota exhausted; no reset.')
        remaining=0 if state['last'] is None else state['last']+SPACING-time.time()
        if remaining<=0:return
        await asyncio.sleep(min(30,remaining))


def prepare(folder):
    folder=Path(folder)
    source=ROOT/'data/experiment/p1_open_grading'
    _,packets,mapping=old.load(source)
    v1,_=old.report(source)
    if v1['summary']['attempted']!=120:raise ValueError('Complete and retain local v1 first.')
    failed=json.loads((ROOT/'data/experiment/open_instrument_v2_controls/result.json').read_text())
    if failed['passed']:raise ValueError('No unnecessary alternative if the revised local instrument passed.')
    case_path=ROOT/'data/experiment/p1_prepared/p1.cases.json'
    cases={c['id']:c for c in json.loads(case_path.read_text())['cases']}
    byid={r['blind_id']:r for r in mapping}
    public_only([cases[r['case_id']] for r in mapping])  # Before credentials, ledger or any HTTP client.
    rows=[]
    for p in packets:
        response=json.loads(p['prompt'])['response'];identity=byid[p['blind_id']]
        if old.digest_text(response)!=identity['response_sha256']:raise ValueError('Response changed.')
        rows.append({'id':p['blind_id'],'packet':local.preprocess(cases[identity['case_id']],response)})
    controls=local.controls()
    chunks=batches(controls);p1=batches(rows)
    if len(chunks)!=2 or len(p1)!=11:raise ValueError('Unexpected batch plan.')
    folder.mkdir(parents=True,exist_ok=False)
    capture.write_new(folder/'controls.json',controls);capture.write_new(folder/'packets.json',rows)
    capture.write_new(folder/'mapping.json',mapping)
    config=load_external(ROOT/'data/groq.external.json')
    require_free(config)
    capacity=quota_state(config)
    if capacity['remaining']<len(chunks)+len(p1):raise ValueError('Insufficient shared Free slots for the fixed plan; no quota increase.')
    provider=next(p for p in config.providers if p.id=='groq-free')
    # Separate experimental limits, not a mutation of the user's operational provider config.
    provider=Provider.model_validate({**provider.model_dump(),'input_token_ceiling':40000,
                                     'output_token_ceiling':OUTPUT,'temperature':0})
    plan={'version':'groq-open-judge-v1','created_at':capture.now(),'model':provider.model,
          'provider':provider.model_dump(mode='json'),'config_sha256':cfg.sha(ROOT/'data/groq.external.json'),
          'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
          'source_sha256':{str(p.relative_to(ROOT)):cfg.sha(p) for p in [Path(__file__),Path(local.__file__),
              Path(old.__file__),ROOT/'external.py',ROOT/'router.py',ROOT/'catalogue.py',
              ROOT/'evaluation/experiment/rubric.py',source/'plan.json',source/'journal.jsonl',
              ROOT/'data/experiment/open_instrument_v2_controls/result.json',case_path]},
          'artifact_sha256':{n:cfg.sha(folder/n) for n in ('controls.json','packets.json','mapping.json')},
          'instructions':INSTRUCTIONS,'batch_size':BATCH,'output_tokens':OUTPUT,'spacing_seconds':SPACING,
          'control_batches':len(chunks),'P1_batches':len(p1),'maximum_calls':len(chunks)+len(p1),
          'public_synthetic_only':True,'human_reviews':0,'P2_P3_calls':0,'new_generator_calls':0,
          'limits':[config.free_daily_limit,config.free_total_limit,config.free_min_interval_seconds],
          'quota_at_preparation':capacity,
          'thresholds':'Same predeclared 21-control axis, critical-error and abstention thresholds as local v2. '
             'If controls fail, no P1 calls. If controls pass, all 120 originals in fixed blind order, once. '
             'No selective replay, batch splitting after failures, quota reset or increased call quotas.',
          'transfer_basis':'Separate experimental evaluator flow for public synthetic P1 material. Original '
             'allow_remote=false remains unchanged for generator routing; no internal or sensitive requests are sent.',
          'limitations':['Model selected after the local instrument failed; not a preregistered comparison of judges.',
              'Small synthetic controls are not human calibration or psychometric validity.',
              'Cloud alias has no locally pinned weight digest; temperature zero is not bitwise reproducibility.',
              'Batch context can create position effects and dependence; no human agreement is claimed.',
              'GPT-OSS-120B is not graded as a generator in this P1; any future use needs an evaluator that does not grade itself.']}
    capture.write_new(folder/'plan.json',plan)
    return plan


def load(folder):
    folder=Path(folder);plan=json.loads((folder/'plan.json').read_text())
    if cfg.sha(ROOT/'data/groq.external.json')!=plan['config_sha256']:raise ValueError('Private provider config changed.')
    for name,sha in plan['source_sha256'].items():
        if cfg.sha(ROOT/name)!=sha:raise ValueError('Judge source changed: '+name)
    for name,sha in plan['artifact_sha256'].items():
        if cfg.sha(folder/name)!=sha:raise ValueError('Judge material changed: '+name)
    return plan


def control_result(folder):
    folder=Path(folder);plan=load(folder)
    controls=json.loads((folder/'controls.json').read_text())
    events=capture.read_lines(folder/'controls-journal.jsonl')
    expected=[{'blind_id':f'CONTROL-{i+1:02d}'} for i in range(len(batches(controls)))]
    if old.pending(expected,events):raise ValueError('Incomplete control batches.')
    results={}
    for event in events:
        if event['event']=='result':results.update(event['result'].get('assessments',{}))
    return local.control_summary([{**r,'assessment':results.get(r['id'])} for r in controls])


async def run(folder, phase):
    folder=Path(folder);plan=load(folder)
    config=load_external(ROOT/'data/groq.external.json');provider=Provider.model_validate(plan['provider'])
    require_free(config)
    if phase=='P1' and not control_result(folder)['passed']:
        raise ValueError('Remote judge failed controls; P1 must remain untouched.')
    rows=json.loads((folder/('controls.json' if phase=='CONTROL' else 'packets.json')).read_text())
    chunks=batches(rows);assignments=[{'blind_id':f'{phase}-{i+1:02d}'} for i in range(len(chunks))]
    journal=folder/('controls-journal.jsonl' if phase=='CONTROL' else 'p1-journal.jsonl')
    if capture.read_lines(journal):raise ValueError('Phase already started; no automatic replay.')
    os.environ[provider.key_env]=read_key()
    reasons=blockers(config,CATALOGUE,provider,connection_test=True)
    if reasons:raise ValueError('Financial readiness failed: '+','.join(reasons))
    active=ROOT/'data/experiment/active-attempt.json'
    with capture.capture_lock():
        for index,(identity,chunk) in enumerate(zip(assignments,chunks)):
            # Includes phase boundary. Short waits preserve communication; quota is never reset.
            await wait_for_slot(config)
            reasons=blockers(config,CATALOGUE,provider,connection_test=True)
            if reasons:raise ValueError('Readiness expired: '+','.join(reasons))
            prompt=INSTRUCTIONS+'\n'+json.dumps({'cases':[{'id':r['id'],**r['packet']} for r in chunk]},ensure_ascii=False)
            request=RouteRequest(prompt=prompt,task='knowledge',privacy='public',allow_remote=True,
                                 max_cost=0,output_tokens=OUTPUT,expected_format='json')
            key=identity['blind_id'];decision={'id':'judge-'+uuid4().hex,'trace':[],'selected':{'id':provider.candidate_id}}
            capture.write_new(active,{'assignment_id':key,'journal':str(journal.resolve()),'created_at':capture.now()})
            capture.append(journal,{'event':'started','blind_id':key,'created_at':capture.now()})
            raw=[]
            text,status=await execute_provider(decision,request,config,provider,ROOT/'data/remote_budget.sqlite',capture_payload=raw.append)
            execution=decision['execution'];unknown=execution.get('outcome_unknown',False)
            result={'status':status,'execution':execution,'raw':raw,'response':text,'assessments':{},
                    'outcome_unknown':unknown,'integrity_ok':not unknown,'ids':[r['id'] for r in chunk]}
            if status==200:
                try:result['assessments']=parse_batch(text,chunk)
                except ValueError:result['parse_error']='invalid_schema_or_ids'
            capture.append(journal,{'event':'result','blind_id':key,'result':result,'finished_at':capture.now()})
            print(key,status,'parsed',len(result['assessments']),flush=True)
            if unknown:raise ValueError('Unknown provider outcome; no further calls.')
            active.unlink()
            if status!=200 or not result['assessments']:raise ValueError('Batch failed; stopped without replay.')
    if phase=='CONTROL':
        summary=control_result(folder)
        capture.write_new(folder/'controls-result.json',{**summary,'journal_sha256':cfg.sha(journal)})
        print(json.dumps(summary,indent=2))


def report(folder):
    folder=Path(folder);plan=load(folder)
    if not control_result(folder)['passed']:raise ValueError('Control gate failed.')
    mapping=json.loads((folder/'mapping.json').read_text())
    events=capture.read_lines(folder/'p1-journal.jsonl')
    expected=[{'blind_id':f'P1-{i+1:02d}'} for i in range(plan['P1_batches'])]
    if old.pending(expected,events):raise ValueError('P1 grading incomplete.')
    results={}
    for e in events:
        if e['event']=='result':results.update(e['result']['assessments'])
    rows=[]
    for identity in mapping:
        a=results[identity['blind_id']]
        rows.append({**identity,'attempted':True,'Q_IA':a['Q_IA'],'verdict':a['scores'],
                     'judge_verdict':a['verdict'],'eligibility_issues':a['eligibility_issues']})
    result={'version':plan['version'],'created_at':capture.now(),'split':'P1',
            'plan_sha256':cfg.sha(folder/'plan.json'),'journal_sha256':cfg.sha(folder/'p1-journal.jsonl'),
            'control_journal_sha256':cfg.sha(folder/'controls-journal.jsonl'),
            'grading_code_commit':plan['source_commit'],'judge_model':plan['model'],
            'summary':old.aggregate(rows),'control_summary':control_result(folder),
            'models':{s:{t:old.aggregate([r for r in rows if r['generator_slot']==s and r['task']==t])
                         for t in old.FAMILIES} for s in ('A','B')},
            'previous_exposure':{str(e).lower():old.aggregate([r for r in rows if r['previous_development_exposure']==e])
                                 for e in (True,False)},
            'api_calls':plan['maximum_calls'],'budget_eur':0,'mode':'free_only','call_quotas_changed':False,
            'human_reviews':0,'P2_P3_inference_calls':0,'new_generator_calls':0,'catalogue_activated':False,
            'limitations':plan['limitations']}
    return result,rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=('prepare','controls','grade','report'))
    p.add_argument('folder',type=Path);a=p.parse_args()
    if a.action=='prepare':print(json.dumps({'maximum_calls':prepare(a.folder)['maximum_calls']}))
    elif a.action in ('controls','grade'):asyncio.run(run(a.folder,'CONTROL' if a.action=='controls' else 'P1'))
    else:
        summary,rows=report(a.folder);capture.write_new(a.folder/'result.json',summary)
        capture.write_new(a.folder/'grades.json',rows)
        candidate=old.candidate(summary);candidate['version']='p1-open-candidate-groq-v1'
        capture.write_new(a.folder/'catalogue.candidate.json',candidate)
        print(json.dumps(summary['summary'],indent=2))
