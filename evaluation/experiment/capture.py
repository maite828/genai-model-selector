"""Local P1 capture with durable attempt journal; formal review is not fabricated."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

import httpx

try:
    from evaluation.experiment import configuration as cfg
except ModuleNotFoundError:
    import configuration as cfg

ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from resources import snapshot as resource_snapshot
CONTROL_PROMPT='Responde solo con el objeto JSON {"estado":"LISTO"}. No añadas otros campos ni texto.'
METRICS=('total_duration','load_duration','prompt_eval_duration','eval_duration','prompt_eval_count','eval_count')


def now():return datetime.now(timezone.utc).isoformat()
def read_lines(path):
    if not path.exists():return []
    # A partial last line is an interruption, not something to silently discard.
    return [json.loads(line) for line in path.read_text().splitlines()]

def append(path,value):
    with path.open('a',encoding='utf-8') as stream:
        stream.write(json.dumps(value,ensure_ascii=False,allow_nan=False)+'\n');stream.flush();os.fsync(stream.fileno())

def write_new(path,value):
    with path.open('x',encoding='utf-8') as stream:
        json.dump(value,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n');stream.flush();os.fsync(stream.fileno())

@contextmanager
def capture_lock():
    path=ROOT/'data/experiment/capture.lock';path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('a') as stream:
        fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:
            if (path.parent/'active-attempt.json').exists():raise ValueError('Previous attempt needs manual recovery; no new capture.')
            yield
        finally:fcntl.flock(stream,fcntl.LOCK_UN)


def load_prepared(folder):
    folder=Path(folder);manifest=json.loads((folder/'manifest.json').read_text())
    if manifest.get('version')!='p1-capture-preparation-v1' or manifest.get('assignment_count')!=200:
        raise ValueError('Not the 200-assignment P1 preparation.')
    for name,digest in manifest['artifact_sha256'].items():
        if Path(name).name!=name or cfg.sha(folder/name)!=digest:raise ValueError('Prepared file changed: '+name)
    path=folder/'local-protocol.v1.json';protocol=cfg.load_protocol(path)
    if cfg.sha(path)!=manifest['config_sha256'] or cfg.sha(path)!=cfg.sha(cfg.CONFIG):raise ValueError('Configuration differs from current pin.')
    for name in ('p1.cases.json','RUBRIC.md'):
        if cfg.sha(folder/name)!=protocol['material_sha256'][name]:raise ValueError('Material differs from pin.')
    if cfg.sha(ROOT/'evaluation/evidence/partitions-commitment.json')!=protocol['material_sha256']['partitions-commitment.json']:
        raise ValueError('Partition commitment differs from pin.')
    cases=json.loads((folder/'p1.cases.json').read_text())['cases']
    rows=read_lines(folder/'P1_assignments_NOT_EXECUTED.jsonl')
    if rows!=cfg.assignments(protocol,cases):raise ValueError('Assignments or payloads changed.')
    return protocol,rows,manifest


def require_review(path,protocol):
    if path is None:raise ValueError('Actual material review record required for formal capture.')
    record=json.loads(Path(path).read_text())
    if record.get('version')!='material-review-record-v1':raise ValueError('Unsupported material review record.')
    expected={**protocol['material_sha256'],'local-protocol.v1.json':cfg.sha(cfg.CONFIG)}
    if record.get('material_sha256')!=expected:raise ValueError('Review refers to different materials or configuration.')
    reviews=record.get('reviews',[])
    if len(reviews)!=2 or {r.get('reviewer') for r in reviews}!={'Maite','Arturo'}:
        raise ValueError('Both authors must declare their actual material review.')
    ids={f'{split}-{prefix}{i:02}' for split,n in [('P1',20),('P2',5),('P3',15)] for prefix in 'KRCSW' for i in range(1,n+1)}
    for r in reviews:
        if r.get('provenance')!='actual_author_declaration' or r.get('rubric_reviewed') is not True or r.get('cross_split_semantic_reviewed') is not True:
            raise ValueError('AI proposals do not constitute author review.')
        reviewed=r.get('reviewed_case_ids',[])
        if len(reviewed)!=200 or set(reviewed)!=ids:raise ValueError('Material review is incomplete.')
        if not isinstance(r.get('evidence_note'),str) or not r['evidence_note'].strip():raise ValueError('Review evidence note required.')
        stamp=datetime.fromisoformat(r['reviewed_at'])
        if stamp.tzinfo is None or stamp>datetime.now(timezone.utc):raise ValueError('Review date must be actual, dated and not in the future.')
    if record.get('unresolved_material_issues')!=[]:raise ValueError('Unresolved material issues remain.')
    return {'file_sha256':cfg.sha(path),'provenance':'author_declarations_not_independently_authenticated','human_scores_created':0}


def verify_partition_copy(path,protocol):
    if path is None:raise ValueError('Committed local partition copy required.')
    path=Path(path);local=json.loads((path/'commitment.json').read_text())
    public=json.loads((ROOT/'evaluation/evidence/partitions-commitment.json').read_text())
    if local['file_sha256']!=public['file_sha256']:raise ValueError('Local partition commitment changed.')
    for name,digest in local['file_sha256'].items():
        if Path(name).name!=name or cfg.sha(path/name)!=digest:raise ValueError('Committed material changed: '+name)
    # P2/P3 are hashed only, not parsed as cases.


def pending(rows,events):
    started=set();results={}
    known={r['assignment_id'] for r in rows}
    for e in events:
        key=e['assignment_id']
        if key not in known:raise ValueError('Journal has an unexpected assignment.')
        if e['event']=='started':
            if key in started or key in results:raise ValueError('Duplicate attempt in journal.')
            started.add(key)
        elif e['event']=='result':
            if key not in started or key in results:raise ValueError('Result without a unique started event.')
            results[key]=e['result']
        else:raise ValueError('Unknown journal event.')
    if started-set(results):raise ValueError('Interrupted attempt needs manual recovery; no replay.')
    if any(r['outcome_unknown'] or not r['protocol_integrity_ok'] for r in results.values()):
        raise ValueError('Uncertain outcome or metadata drift needs manual recovery; no further calls.')
    return [r for r in rows if r['assignment_id'] not in results]


def strict_json_object(text):
    def pairs(items):
        result={}
        for k,v in items:
            if k in result:raise ValueError('Duplicate key.')
            result[k]=v
        return result
    def constant(_):raise ValueError('Nonfinite number.')
    def finite_number(s):
        import math
        number=float(s)
        if not math.isfinite(number):raise ValueError('Nonfinite number.')
        return number
    try:
        result=json.loads(text,object_pairs_hook=pairs,parse_constant=constant,parse_float=finite_number)
        return isinstance(result,dict)
    except (ValueError,TypeError,RecursionError):return False


def generate(row,protocol,transport=None):
    timeout=protocol['generation']['attempt_timeout_seconds']
    resources_before=resource_snapshot();started_at=now()
    started=time.perf_counter();raw=None;reason=None;status=None;unknown=True
    try:
        # Enforce total wall time including load/read, not only per-socket inactivity.
        # POSIX timer is confined to the main-thread synchronous CLI/runner.
        with wall_timeout(timeout):
            with httpx.Client(base_url=cfg.BASE_URL,timeout=timeout,trust_env=False,follow_redirects=False,transport=transport) as client:
                response=client.post('/api/generate',json=row['payload']);status=response.status_code
                if status==200:
                    raw=response.json()
                    if not isinstance(raw,dict):raw=None;reason='invalid_provider_envelope'
                else:reason='http_error'
    except (httpx.TimeoutException,TimeoutError):reason='timeout'
    except (httpx.HTTPError,ValueError):reason='transport_or_decode_error'
    elapsed=time.perf_counter()-started;finished_at=now();resources_after=resource_snapshot()
    text=raw.get('response') if raw and isinstance(raw.get('response'),str) else None
    done=raw.get('done') if raw else None
    finish=raw.get('done_reason') if raw else None
    unknown=done is not True
    nonempty=isinstance(text,str) and bool(text.strip())
    format_ok=nonempty and (row['payload'].get('format')!='json' or strict_json_object(text))
    completed=done is True and finish=='stop' and format_ok
    if reason is None:
        reason='truncated' if finish=='length' else 'unfinished' if done is not True else 'empty_response' if not nonempty else 'invalid_format' if not format_ok else 'unexpected_finish' if finish!='stop' else None
    integrity_ok=bool(raw and raw.get('model')==row['payload']['model'])
    return {'status':'completed' if completed else 'invalid' if done is True else 'uncertain',
            'reason':reason,'response':text,'done':done,'done_reason':finish,'http_status':status,
            'wall_seconds':elapsed,'request_started_at':started_at,'request_finished_at':finished_at,
            'resources_before':resources_before,'resources_after':resources_after,
            'energy_joules':None,'emissions_gco2e':None,'complete_cost_eur':None,'human_Q':None,'provider_metrics':{k:raw.get(k) if raw else None for k in METRICS},
            'reported_model':raw.get('model') if raw else None,'outcome_unknown':unknown,
            'truncated':finish=='length','format_valid':bool(format_ok),'protocol_integrity_ok':integrity_ok}

@contextmanager
def wall_timeout(seconds):
    import signal
    old_handler=signal.getsignal(signal.SIGALRM);old_timer=signal.getitimer(signal.ITIMER_REAL)
    if old_timer[0]:raise RuntimeError('An existing wall timer must not be overridden.')
    def expired(*_):raise TimeoutError('Generation wall limit reached.')
    signal.signal(signal.SIGALRM,expired);signal.setitimer(signal.ITIMER_REAL,seconds)
    try:yield
    finally:
        signal.setitimer(signal.ITIMER_REAL,0);signal.signal(signal.SIGALRM,old_handler)


def environment():
    return {'python':platform.python_version(),'packages':{n:version(n) for n in ('httpx','pydantic','langgraph')},
            'commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
            'tracked_changes_present':bool(subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=ROOT,text=True).strip()),
            'capture_sha256':cfg.sha(__file__),'configuration_sha256':cfg.sha(cfg.CONFIG)}


def run_rows(folder,protocol,rows,*,transport=None):
    journal=folder/'capture-journal.jsonl'
    seen={e['assignment_id'] for e in read_lines(journal)}
    if seen & {r['assignment_id'] for r in rows}:raise ValueError('Assignment already attempted; no replay.')
    completed=0
    for row in rows:
        before=cfg.observe(protocol,transport)
        active=ROOT/'data/experiment/active-attempt.json'
        write_new(active,{'created_at':now(),'assignment_id':row['assignment_id'],'journal':str(journal.resolve())})
        append(journal,{'event':'started','assignment_id':row['assignment_id'],'created_at':now(),'expected_digest':row['expected_model_digest']})
        result=generate(row,protocol,transport)
        try:cfg.observe(protocol,transport)
        except (ValueError,httpx.HTTPError,KeyError):
            result['protocol_integrity_ok']=False;result['integrity_reason']='post_generation_metadata_check_failed'
        result['verified_digest']=row['expected_model_digest'];result['ollama_version']=before['ollama_version']
        append(journal,{'event':'result','assignment_id':row['assignment_id'],'case_id':row['case_id'],'generator_slot':row['generator_slot'],'created_at':now(),'result':result})
        completed+=1
        print(json.dumps({'assignment_id':row['assignment_id'],'status':result['status'],'reason':result['reason']},ensure_ascii=False),flush=True)
        if result['outcome_unknown'] or not result['protocol_integrity_ok']:break
        active.unlink()
    return completed


def capture(folder,*,execute=False,limit=200,review_record=None,snapshot=None,transport=None):
    if not 1<=limit<=200:raise ValueError('Limit must be 1..200.')
    folder=Path(folder);protocol,rows,manifest=load_prepared(folder)
    todo=pending(rows,read_lines(folder/'capture-journal.jsonl'))
    if not execute:return {'state':'dry_run','pending':len(todo),'planned_limit':limit,'network_calls':0,'formal_execution_allowed':False}
    review=require_review(review_record,protocol);verify_partition_copy(snapshot,protocol)
    with capture_lock():
        todo=pending(rows,read_lines(folder/'capture-journal.jsonl'))
        receipt=folder/'capture-start.json'
        if receipt.exists():
            original=json.loads(receipt.read_text())
            if original['review_record_sha256']!=review['file_sha256'] or original['prepared_manifest_sha256']!=cfg.sha(folder/'manifest.json') or original['environment']['capture_sha256']!=cfg.sha(__file__):
                raise ValueError('Capture inputs or review record changed.')
        else:
            write_new(receipt,{'created_at':now(),'purpose':'formal_P1_characterization','prepared_manifest_sha256':cfg.sha(folder/'manifest.json'),
                              'review_record_sha256':review['file_sha256'],'review_provenance':review['provenance'],'environment':environment()})
        n=run_rows(folder,protocol,todo[:limit],transport=transport)
    return {'state':'capture_attempted','new_attempts':n,'journal':str(folder/'capture-journal.jsonl'),'human_scores_created':0}


def smoke(folder,transport=None):
    protocol=cfg.load_protocol();folder=Path(folder)
    with capture_lock():
        folder.mkdir(parents=True,exist_ok=False)
        rows=[]
        for model in protocol['generators']:
            rows.append({'assignment_id':'CONTROL-'+model['slot'],'case_id':'CONTROL_NOT_P1_P2_P3','generator_slot':model['slot'],
                         'expected_model_digest':model['digest'],'payload':{'model':model['name'],'prompt':CONTROL_PROMPT,'format':'json','stream':False,'keep_alive':protocol['generation']['keep_alive'],'options':dict(protocol['generation']['options'])}})
        write_new(folder/'smoke-manifest.json',{'purpose':'fixed_literal_integration_control_not_formal_experiment','created_at':now(),'environment':environment(),
                                               'P1_P2_P3_cases_used':0,'planned_inferences':2,'protocol':protocol})
        n=run_rows(folder,protocol,rows,transport=transport)
    events=read_lines(folder/'capture-journal.jsonl')
    results=[e for e in events if e['event']=='result']
    matches=[]
    for e in results:
        r=e['result']
        matched=r['status']=='completed' and r['protocol_integrity_ok'] and strict_json_object(r['response']) and json.loads(r['response'])=={'estado':'LISTO'}
        matches.append({'generator_slot':e['generator_slot'],'literal_reference_match':bool(matched),'status':r['status'],'protocol_integrity_ok':r['protocol_integrity_ok']})
    summary={'state':'smoke_finished','attempts':n,'counts_toward_430':False,'P1_P2_P3_cases_used':0,'controls':matches}
    write_new(folder/'smoke-summary.json',summary)
    return summary

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    mode=parser.add_mutually_exclusive_group();mode.add_argument('--execute',action='store_true');mode.add_argument('--smoke',action='store_true')
    parser.add_argument('--limit',type=int,default=200);parser.add_argument('--review-record',type=Path);parser.add_argument('--snapshot',type=Path)
    args=parser.parse_args()
    print(json.dumps(smoke(args.folder) if args.smoke else capture(args.folder,execute=args.execute,limit=args.limit,review_record=args.review_record,snapshot=args.snapshot),ensure_ascii=False,indent=2))
