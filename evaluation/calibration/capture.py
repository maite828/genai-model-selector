"""Resumable exploratory capture. No inference unless --execute is supplied.

Responses stay in ignored data; reviewers receive no model names or timings.
Generated code is never executed. P2/P3 cannot be loaded here.
"""
import argparse
import asyncio
from collections import Counter
from contextlib import closing, contextmanager
import csv
from datetime import datetime, timezone
import fcntl
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import shutil
import sqlite3
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import httpx
from catalogue import CATALOGUE
from external import blockers, execute_provider, load_external
from execution import InvalidOutput, validate_output
from groq_setup import CONFIG_PATH, read_key
from router import RouteRequest, analyze
from evaluation.calibration.prepare import MODELS, validate

LEDGER=ROOT/'data/remote_budget.sqlite'
OPTIONS={'num_ctx':4096,'num_predict':512,'temperature':0,'seed':42}


def now():return datetime.now(timezone.utc).isoformat()
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,value):
    temporary=path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    temporary.replace(path)
def append(path,value):
    with path.open('a',encoding='utf-8') as stream:
        stream.write(json.dumps(value,ensure_ascii=False)+'\n');stream.flush();os.fsync(stream.fileno())
def lines(path):
    return [json.loads(s) for s in path.read_text(encoding='utf-8').splitlines()] if path.exists() else []


def load_material(out):
    manifest=json.loads((out/'manifest.json').read_text())
    for name,sha in manifest['source_sha256'].items():
        if digest(out/'snapshot_material'/name)!=sha:raise ValueError('Prepared material changed: '+name)
    data=json.loads((out/'snapshot_material/cases.json').read_text())
    validate(data)
    requests=lines(out/'requests.jsonl')
    expected=[{'case_id':c['id'],'prompt':c['prompt'],'task':c['task'],'privacy':'public','allow_remote':True,
               'expected_format':'json' if 'expected_json' in c else 'text','output_tokens':512} for c in data['cases']]
    if requests!=expected:raise ValueError('Requests differ from the frozen case material.')
    matrix=json.loads((out/'RESTRINGIDO_execution_plan.json').read_text())
    pairs={(r['case_id'],r['model_id']) for r in matrix}
    if len(matrix)!=75 or len({r['response_id'] for r in matrix})!=75 or pairs!={(c['id'],m) for c in data['cases'] for m in MODELS}:
        raise ValueError('Invalid assignment matrix.')
    if any(r['requested_model']!=MODELS[r['model_id']] for r in matrix):raise ValueError('Model binding changed.')
    return data,{r['case_id']:r for r in requests},matrix


@contextmanager
def capture_lock():
    path=ROOT/'data/calibration/capture.lock';path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('a') as stream:
        fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:yield
        finally:fcntl.flock(stream,fcntl.LOCK_UN)


def packets(out,data,matrix,records):
    by_response={r['response_id']:r for r in records};by_case={c['id']:c for c in data['cases']}
    snapshots=out/'review_snapshots';snapshots.mkdir(exist_ok=True)
    folder=snapshots/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ_')+str(time.time_ns()%1000000))
    folder.mkdir()
    for reviewer in ('Maite','Arturo'):
        target=folder/('evaluacion_'+reviewer);target.mkdir()
        shutil.copyfile(out/'snapshot_material/RUBRIC.md',target/'RUBRIC.md')
        original=out/('evaluacion_'+reviewer)/'puntuaciones.csv'
        with original.open(encoding='utf-8-sig',newline='') as stream:
            reader=csv.DictReader(stream);fields=reader.fieldnames;rows=list(reader)
        anonymous=[];text=['# Cuaderno independiente: '+reviewer,'',
            f'Captura exploratoria: {len(records)}/75 asignaciones con resultado. No es una evaluacion humana completada.',
            'No consultar modelos, tiempos ni notas del otro evaluador. Las filas pendientes no son ceros.','']
        for row in rows:
            r=by_response.get(row['response_id']);case=by_case[row['case_id']]
            status=r['status'] if r else 'not_executed';response=r.get('response') if r else None
            truncated=bool(r and r.get('done_reason')=='length')
            row.update(estado=status,truncada=str(truncated).lower() if r else '')
            anonymous.append({'response_id':row['response_id'],'case_id':case['id'],'status':status,
                              'truncated':truncated,'response':response})
            text += ['## '+row['response_id']+' | '+case['id'],'','Estado: '+status+'; truncada: '+str(truncated),
                     '','### Enunciado','',case['prompt'],'','### Respuesta','']
            text += ['    '+s for s in (response if response is not None else '[Sin respuesta disponible; no puntuar como cero]').splitlines()]
            text += ['','### Tres puntos esperados','']+['- '+s for s in case['expected_points']]
            text += ['','### Errores criticos','']+['- '+s for s in case['critical_errors']]
            text += ['','### Formato','']+['- '+s for s in case['format_checks']]
            for key in ('expected_json','code_tests'):
                if key in case:text += ['','### Referencia; codigo no ejecutado','']+['    '+s for s in json.dumps(case[key],ensure_ascii=False,indent=2).splitlines()]
            text += ['']
        write(target/'respuestas_anonimas.json',anonymous)
        (target/'CUADERNO.md').write_text('\n'.join(text),encoding='utf-8')
        with (target/'puntuaciones.csv').open('w',encoding='utf-8-sig',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(rows)
    return folder


async def local_capture(request,model,expected_digest):
    async with asyncio.timeout(120):
        async with httpx.AsyncClient(base_url='http://127.0.0.1:11434',timeout=110,trust_env=False,follow_redirects=False) as client:
            tags=(await client.get('/api/tags')).raise_for_status().json()
            entry=next(m for m in tags['models'] if m['name']==model)
            info=(await client.post('/api/show',json={'model':model})).raise_for_status().json()
            if any(obj.get(k) for obj in (entry,info) for k in ('remote_host','remote_model')) or 'cloud' in model.lower():
                raise ValueError('Local model is cloud backed.')
            if expected_digest and entry['digest']!=expected_digest:raise ValueError('Local model digest changed.')
            payload={'model':model,'prompt':request.prompt,'stream':False,'keep_alive':'5m','options':OPTIONS}
            if request.expected_format=='json':payload['format']='json'
            response=(await client.post('/api/generate',json=payload)).raise_for_status().json()
            final_tags=(await client.get('/api/tags')).raise_for_status().json()
            final_entry=next(m for m in final_tags['models'] if m['name']==model)
            if final_entry['digest']!=entry['digest']:raise ValueError('Local model digest changed during generation.')
            result={'response':response.get('response') if isinstance(response.get('response'),str) else None,
                    'done_reason':response.get('done_reason'),'model_digest':entry['digest'],
                    'provider_metrics':{k:response.get(k) for k in ('total_duration','load_duration','prompt_eval_duration',
                        'eval_duration','prompt_eval_count','eval_count')}}
            try:validate_output(response,request.expected_format);result['status']='completed'
            except InvalidOutput as error:result.update(status='invalid',reason=str(error))
            result['outcome_unknown']=response.get('done') is not True
            return result


def free_slots(config):
    if not LEDGER.exists():return min(config.free_daily_limit,config.free_total_limit)
    with closing(sqlite3.connect(LEDGER)) as conn:
        exists=conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='free_attempts'").fetchone()
        if not exists:return min(config.free_daily_limit,config.free_total_limit)
        start=int(time.time()//86400)*86400
        total,daily=conn.execute('SELECT COUNT(*),COALESCE(SUM(created_at>=?),0) FROM free_attempts',(start,)).fetchone()
    return max(0,min(config.free_daily_limit-daily,config.free_total_limit-total))


async def remote_capture(request,config,decision_id):
    provider=next(p for p in config.providers if p.id=='groq-free')
    reasons=blockers(config,CATALOGUE,provider,connection_test=True)
    if config.mode!='free_only':reasons.append('free_mode_required')
    if request.privacy!='public' or not request.allow_remote or analyze({'request':request.model_dump()})['analysis']['local_only']:
        reasons.append('public_synthetic_request_required')
    if reasons:return {'status':'not_sent','reason':reasons[0],'outcome_unknown':False}
    captured={}
    def capture(data):
        choices=data.get('choices')
        if isinstance(choices,list) and len(choices)==1:
            content=choices[0].get('message',{}).get('content')
            captured.update(response=content if isinstance(content,str) else None,done_reason=choices[0].get('finish_reason'))
        captured['provider_usage']=data.get('usage')
        captured['reported_model']=data.get('model')
    decision={'id':decision_id,'trace':[],'selected':None,'status':'characterization_attempt'}
    text,status=await execute_provider(decision,request,config,provider,LEDGER,capture_payload=capture)
    execution=decision['execution']
    return {**captured,'response':text if text is not None else captured.get('response'),
            'status':'completed' if status==200 else 'not_sent' if not execution['attempts'] else 'invalid' if captured.get('response') else 'error',
            'reason':execution.get('reason'),'http_status':status,'execution':execution,
            'outcome_unknown':execution.get('outcome_unknown',False)}


async def capture(out,model_ids,limit,execute=False):
    data,requests,matrix=load_material(out)
    journal=out/'RESTRINGIDO_capture_journal.jsonl';results=out/'RESTRINGIDO_responses.jsonl'
    records=lines(results);done={r['response_id'] for r in records}
    if any(r.get('outcome_unknown') and r['model_id']!='groq-free' for r in records) and any(m!='groq-free' for m in model_ids):
        raise RuntimeError('A local inference has an unknown outcome; verify and recover Ollama before further local capture.')
    events=lines(journal)
    latest={e['response_id']:e for e in events}
    unresolved=[e for e in latest.values() if e['event']=='started' and e['response_id'] not in done]
    if unresolved:raise RuntimeError('Interrupted attempts require manual recovery; no automatic replay.')
    pending=[r for r in matrix if r['model_id'] in model_ids and r['response_id'] not in done]
    if not execute:return {'state':'dry_run','pending':len(pending),'network_calls':0,'planned_limit_per_lane':limit}
    state_path=out/'capture_manifest.json'
    old=json.loads(state_path.read_text()) if state_path.exists() else {}
    fingerprints={str(p.relative_to(out)):digest(p) for p in (out/'requests.jsonl',out/'RESTRINGIDO_execution_plan.json',out/'snapshot_material/cases.json')}
    if old and old['input_sha256']!=fingerprints:raise ValueError('Capture inputs changed since first execution.')
    state={**old,'state':'running','started_at':old.get('started_at',now()),'input_sha256':fingerprints,
           'scope':'exploratory P1 seed; no final test; human rubric review pending',
           'schedule':'Local models in separate sequential blocks; Groq in parallel lane; not counterbalanced.',
           'system':platform.platform(),'python':platform.python_version(),'options_local':OPTIONS,
           'versions':{p:version(p) for p in ('httpx','pydantic','langgraph')},'stops':[]}
    snap=out/'capture_source';snap.mkdir(exist_ok=True)
    source_files=[Path(__file__),ROOT/'external.py',ROOT/'execution.py',ROOT/'router.py',ROOT/'catalogue.py',ROOT/'groq_setup.py',ROOT/'requirements.lock']
    hashes={str(p.relative_to(ROOT)):digest(p) for p in source_files}
    if old and old['capture_source_sha256']!=hashes:raise ValueError('Capture software changed; preserve this run and prepare a new one.')
    state['capture_source_sha256']=hashes
    for p in source_files:shutil.copyfile(p,snap/p.name)
    state['capture_commit']=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    state['capture_working_tree_modified']=bool(subprocess.check_output(['git','status','--porcelain'],cwd=ROOT,text=True))
    write(state_path,state)
    config=None
    if 'groq-free' in model_ids:
        config=load_external(CONFIG_PATH)
        if not os.getenv('GROQ_API_KEY'):os.environ['GROQ_API_KEY']=read_key() or ''
        active=config.model_dump_json()
        if old.get('external_config_sha256') and old['external_config_sha256']!=hashlib.sha256(active.encode()).hexdigest():
            raise ValueError('Groq configuration changed during this capture.')
        state['external_config_sha256']=hashlib.sha256(active.encode()).hexdigest()
        write(out/'RESTRINGIDO_external_config.json',json.loads(active))
    digests=dict(old.get('model_digests',{}))
    async def lane(ids):
        for model_id in ids:
            scheduled=[r for r in pending if r['model_id']==model_id][:limit]
            if model_id=='groq-free':
                slots=free_slots(config)
                if len(scheduled)>slots:state['stops'].append({'model_id':model_id,'reason':'remaining_free_quota','deferred':len(scheduled)-slots})
                scheduled=scheduled[:slots]
            for index,item in enumerate(scheduled):
                if model_id=='groq-free' and index:await asyncio.sleep(config.free_min_interval_seconds+1)
                request=RouteRequest(**{k:v for k,v in requests[item['case_id']].items() if k!='case_id'})
                append(journal,{'event':'started','response_id':item['response_id'],'model_id':model_id,'at':now()})
                record={k:v for k,v in item.items() if k!='state'}
                record['started_at']=now()
                start=time.perf_counter()
                try:
                    answer=await (remote_capture(request,config,item['response_id']) if model_id=='groq-free'
                                  else local_capture(request,item['requested_model'],digests.get(model_id)))
                except (TimeoutError,httpx.TimeoutException):answer={'status':'timeout','outcome_unknown':True,'reason':'timeout'}
                except httpx.HTTPError:answer={'status':'error','outcome_unknown':True,'reason':'transport_or_http_error'}
                except (ValueError,KeyError,TypeError,AttributeError,StopIteration):answer={'status':'error','outcome_unknown':True,'reason':'invalid_provider_or_binding'}
                record.update(answer,wall_ms=round((time.perf_counter()-start)*1000,3),finished_at=now(),sequence=len(records)+1)
                if record['status']!='not_sent':
                    append(results,record);records.append(record)
                    if record.get('model_digest'):digests[model_id]=record['model_digest']
                append(journal,{'event':'finished','response_id':item['response_id'],'model_id':model_id,'at':now(),'status':record['status']})
                state.update(captured_responses=len(records),statuses=dict(Counter(r['status'] for r in records)),model_digests=digests)
                write(state_path,state)
                print(json.dumps({'captured':len(records),'planned':75,'model':model_id,'case':item['case_id'],'status':record['status']},ensure_ascii=False),flush=True)
                if record['outcome_unknown'] or record['status'] in ('not_sent','error','timeout'):
                    state['stops'].append({'model_id':model_id,'reason':record.get('reason')});return
    try:
        await asyncio.gather(lane([m for m in model_ids if m!='groq-free']),lane(['groq-free'] if 'groq-free' in model_ids else []))
    finally:
        state.update(state='finished' if len(records)==75 else 'partial',updated_at=now(),captured_responses=len(records),
                     statuses=dict(Counter(r['status'] for r in records)),model_digests=digests)
        state['latest_review_snapshot']=str(packets(out,data,matrix,records).relative_to(out))
        write(state_path,state)
    return state


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Captura exploratoria P1; por defecto solo planifica')
    parser.add_argument('prepared',type=Path)
    parser.add_argument('--models',nargs='+',choices=list(MODELS),default=list(MODELS))
    parser.add_argument('--limit',type=int,default=25)
    parser.add_argument('--execute',action='store_true')
    args=parser.parse_args()
    if not 1<=args.limit<=25:parser.error('El limite por modelo debe estar entre 1 y 25.')
    with capture_lock():
        print(json.dumps(asyncio.run(capture(args.prepared.resolve(),list(dict.fromkeys(args.models)),args.limit,args.execute)),ensure_ascii=False,indent=2))
