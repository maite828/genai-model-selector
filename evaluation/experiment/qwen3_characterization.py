"""Local-only Qwen3 reasoning candidate, separate from the frozen original P1."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

import httpx
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from resources import snapshot as resources
from evaluation.experiment import capture, configuration as cfg, summarize

MODEL='qwen3:8b'
PREPARED=ROOT/'data/experiment/p1_prepared'
PIN=Path(__file__).with_name('qwen3-reasoning-protocol.json')
BASE='http://127.0.0.1:11434'
CASE_IDS=[f'P1-R{i:02d}' for i in range(1,21)]
OPTIONS={'num_ctx':8192,'num_predict':4096,'temperature':.6,'top_p':.95,'top_k':20,'min_p':0,'seed':42}
CONTROL='Devuelve únicamente el objeto JSON {"estado":"LISTO"}.'
SOURCES=('resources.py','evaluation/experiment/capture.py','evaluation/experiment/configuration.py',
         'evaluation/experiment/rubric.py','evaluation/experiment/summarize.py',
         'evaluation/experiment/qwen3_characterization.py','evaluation/experiment/qwen3-reasoning-protocol.json')


def metadata(transport=None):
    with httpx.Client(base_url=BASE,timeout=15,trust_env=False,follow_redirects=False,transport=transport) as c:
        service=c.get('/api/version').raise_for_status().json()['version']
        tags=c.get('/api/tags').raise_for_status().json()['models']
        model=next((x for x in tags if x.get('name')==MODEL),None)
        if model is None:raise ValueError('Qwen3 8B is not installed locally.')
        show=c.post('/api/show',json={'model':MODEL}).raise_for_status().json()
    if any(x.get(k) for x in (model,show) for k in ('remote_host','remote_model')):
        raise ValueError('Cloud-backed models are prohibited in this local capture.')
    if model.get('details',{}).get('quantization_level')!='Q4_K_M' or 'thinking' not in show.get('capabilities',[]):
        raise ValueError('Unexpected quantization or missing thinking capability.')
    digest=model.get('digest','')
    if len(digest)!=64 or any(c not in '0123456789abcdef' for c in digest):raise ValueError('Invalid local model digest.')
    return {'model':MODEL,'digest':digest,'quantization':'Q4_K_M','model_bytes':model['size'],
            'ollama_version':service,'capabilities':show['capabilities'],
            **{name+'_sha256':hashlib.sha256(show.get(name,'').encode()).hexdigest() for name in ('template','system','parameters')},
            'thinking_metadata':show.get('thinking'),'inference_endpoint':BASE+'/api/chat'}


def pin():
    p=json.loads(PIN.read_text())
    expected={'version':'qwen3-public-reasoning-v2','model':MODEL,'api':'/api/chat','endpoint':BASE,
              'case_ids':CASE_IDS,'think':True,'format':'json','stream':False,'keep_alive':'5m',
              'options':OPTIONS,'attempt_timeout_seconds':240,'attempts_per_assignment':1}
    if any(p.get(k)!=v for k,v in expected.items()):raise ValueError('Unsupported local candidate protocol.')
    return p


def observe(expected,transport=None):
    current=metadata(transport)
    if current!=expected:raise ValueError('Local model or service metadata changed.')
    return current


def payload(prompt):
    return {'model':MODEL,'messages':[{'role':'user','content':prompt}],'think':True,'format':'json','stream':False,
            'keep_alive':'5m','options':dict(OPTIONS)}


def cases_and_rows():
    capture.load_prepared(PREPARED)
    cases=sorted((c for c in json.loads((PREPARED/'p1.cases.json').read_text())['cases'] if c['task']=='reasoning'),key=lambda c:c['id'])
    if [c['id'] for c in cases]!=CASE_IDS:raise ValueError('Only the twenty original P1 reasoning cases are supported.')
    if any(c.get('privacy')!='public' or c.get('public_synthetic') is not True or c.get('allow_remote') is not False for c in cases):
        raise ValueError('This candidate accepts only unchanged public synthetic local P1 material.')
    rows=[{'assignment_id':c['id']+'-Q3','case_id':c['id'],'expected':c['expected_json'],
           'payload':payload(c['prompt'])} for c in cases]
    return cases,rows


def source_bindings():return {s:cfg.sha(ROOT/s) for s in SOURCES}


def prepare(folder,snapshot,transport=None):
    p=pin();cases,rows=cases_and_rows();original,_,_=capture.load_prepared(PREPARED)
    capture.verify_partition_copy(snapshot,original)  # Hash sealed P2/P3 bytes only.
    observed=metadata(transport)
    if observed!=p['installed_model']:raise ValueError('Installed model differs from the public metadata pin.')
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=False)
    for name,value in [('cases.json',cases),('assignments.json',rows),('protocol.json',p)]:capture.write_new(folder/name,value)
    plan={'version':'qwen3-candidate-capture-v1','created_at':capture.now(),
          'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
          'source_sha256':source_bindings(),
          'artifact_sha256':{n:cfg.sha(folder/n) for n in ('cases.json','assignments.json','protocol.json')},
          'original_p1_sha256':cfg.sha(PREPARED/'p1.cases.json'),
          'original_local_journal_sha256':cfg.sha(PREPARED/'capture-journal.jsonl'),
          'mistral_result_sha256':cfg.sha(ROOT/'data/mistral/p1-reasoning/result.json'),
          'planned_candidate_inferences':20,'control_inferences':2,'original_local_430_changed':False,
          'human_reviews':0,'P2_P3_inference_calls':0,'remote_api_calls':0,'resources_before':resources(),
          'prior_exposure':'All twenty prompts and original local/Mistral outputs already inspected. This is post-diagnostic candidate characterization, not independent final P3.',
          'warm_state':'Two separate literal controls precede P1: retired generate JSON and current chat JSON. No forced unload or identical thermal state; load time retained.',
          'failure_policy':'One attempt per case; persist decoded reply before scoring. Preserve invalid/truncated output; unknown outcome or metadata drift stops without replay.',
          'token_scope':'eval_count is retained as reported by Ollama. A separate reasoning/answer token count is unknown unless explicitly reported; text length is not tokenization.',
          'catalogue_activated':False,'energy_kwh':None,'emissions_gco2e':None,'complete_cost_eur':None}
    capture.write_new(folder/'plan.json',plan);return {'planned':20,'control':2,'model':MODEL,'digest':observed['digest']}


def load(folder):
    folder=Path(folder);p=pin();plan=json.loads((folder/'plan.json').read_text())
    if plan.get('version')!='qwen3-candidate-capture-v1':raise ValueError('Unsupported candidate capture.')
    if plan['source_sha256']!=source_bindings():raise ValueError('Source changed; no continuation under the old plan.')
    for name,digest in plan['artifact_sha256'].items():
        if Path(name).name!=name or cfg.sha(folder/name)!=digest:raise ValueError('Frozen capture artifact changed.')
    if json.loads((folder/'protocol.json').read_text())!=p:raise ValueError('Protocol changed.')
    for name,key in [('p1.cases.json','original_p1_sha256'),('capture-journal.jsonl','original_local_journal_sha256')]:
        if cfg.sha(PREPARED/name)!=plan[key]:raise ValueError('Original local P1 evidence changed.')
    if cfg.sha(ROOT/'data/mistral/p1-reasoning/result.json')!=plan['mistral_result_sha256']:raise ValueError('Mistral comparison changed.')
    cases,rows=cases_and_rows()
    if json.loads((folder/'cases.json').read_text())!=cases or json.loads((folder/'assignments.json').read_text())!=rows:
        raise ValueError('Candidate prompts differ from original P1.')
    return plan,p,cases,rows


def omit_thinking(data):
    safe=deepcopy(data)
    if isinstance(safe,dict) and 'thinking' in safe:
        safe['thinking_present']=isinstance(safe['thinking'],str) and bool(safe['thinking'])
        safe['thinking']=None;safe['thinking_omitted']=True
    if isinstance(safe,dict) and isinstance(safe.get('message'),dict) and 'thinking' in safe['message']:
        value=safe['message'].pop('thinking')
        safe['message']['thinking_present']=isinstance(value,str) and bool(value)
        safe['message']['thinking_omitted']=True
    return safe


def ollama_status(transport=None):
    try:
        with httpx.Client(base_url=BASE,timeout=10,trust_env=False,transport=transport) as c:
            data=c.get('/api/ps').raise_for_status().json()
        return {'observed_at':capture.now(),'models':[{k:x.get(k) for k in ('name','digest','size','size_vram','context_length')} for x in data.get('models',[])],
                'scope':'Ollama-reported loaded model allocations, not a physical RAM/RSS measurement.'}
    except (httpx.HTTPError,ValueError,TypeError):return {'models':None,'observation_failed':True}


def generate(row,protocol,folder,transport=None):
    started=time.perf_counter();before=resources();raw=None;http_status=None;reason=None
    try:
        with capture.wall_timeout(protocol['attempt_timeout_seconds']):
            with httpx.Client(base_url=BASE,timeout=protocol['attempt_timeout_seconds'],trust_env=False,follow_redirects=False,transport=transport) as c:
                response=c.post('/api/chat',json=row['payload']);http_status=response.status_code
                if http_status!=200:reason='http_error'
                else:
                    raw=omit_thinking(response.json())
                    # Persist before interpreting schema, reference values or metrics.
                    capture.append(folder/'provider-replies.jsonl',{'assignment_id':row['assignment_id'],'received_at':capture.now(),'payload':raw})
    except (httpx.TimeoutException,TimeoutError):reason='timeout'
    except (httpx.HTTPError,ValueError,TypeError):reason='transport_or_decode_error'
    elapsed=time.perf_counter()-started
    identity=isinstance(raw,dict) and raw.get('model')==MODEL
    terminal=bool(identity and raw.get('done') is True and raw.get('done_reason') in ('stop','length'))
    message=raw.get('message') if isinstance(raw,dict) else None
    text=message.get('content') if isinstance(message,dict) and isinstance(message.get('content'),str) and not message.get('tool_calls') else None
    check=summarize.reference_check(text,row['expected']) if text and identity else None
    completed=bool(terminal and raw['done_reason']=='stop' and check and check['json_object_valid'])
    if reason is None:reason=None if completed else 'truncated' if terminal and raw['done_reason']=='length' else 'invalid_json_or_empty' if terminal else 'invalid_provider_envelope'
    metrics={k:raw.get(k) if isinstance(raw,dict) else None for k in capture.METRICS}
    return {'status':'completed' if completed else 'invalid' if terminal else 'uncertain','reason':reason,
            'http_status':http_status,'response':text,'truncated':bool(terminal and raw['done_reason']=='length'),
            'done_reason':raw.get('done_reason') if isinstance(raw,dict) else None,
            'outcome_unknown':not terminal,'protocol_integrity_ok':bool(identity),'wall_seconds':elapsed,
            'provider_metrics':metrics,'reference_check':check,'resources_before':before,'resources_after':resources(),
            'ollama_loaded_after':ollama_status(transport),'thinking_present':message.get('thinking_present') if isinstance(message,dict) else None,
            'reasoning_tokens':None,'answer_tokens':None,'Q_IA':None,'energy_kwh':None,'complete_cost_eur':None}


def run_rows(folder,protocol,rows,transport=None):
    journal=folder/'journal.jsonl';todo=capture.pending(rows,capture.read_lines(journal))
    n=0
    for row in todo:
        observe(protocol['installed_model'],transport)
        active=ROOT/'data/experiment/active-attempt.json'
        capture.write_new(active,{'assignment_id':row['assignment_id'],'journal':str(journal.resolve()),'created_at':capture.now()})
        capture.append(journal,{'event':'started','assignment_id':row['assignment_id'],'case_id':row['case_id'],'created_at':capture.now()})
        result=generate(row,protocol,folder,transport)
        try:observe(protocol['installed_model'],transport)
        except (ValueError,httpx.HTTPError,KeyError):result['protocol_integrity_ok']=False;result['integrity_reason']='post_generation_metadata_changed'
        capture.append(journal,{'event':'result','assignment_id':row['assignment_id'],'case_id':row['case_id'],'finished_at':capture.now(),'result':result})
        n+=1;print(json.dumps({'assignment_id':row['assignment_id'],'status':result['status'],'reason':result['reason'],'wall_seconds':round(result['wall_seconds'],3)},ensure_ascii=False),flush=True)
        if result['outcome_unknown'] or not result['protocol_integrity_ok']:raise ValueError('Uncertain generation or model drift; stopped without replay.')
        active.unlink()
    return n


def execute(folder,control=False,transport=None):
    folder=Path(folder);plan,p,cases,rows=load(folder)
    with capture.capture_lock():
        if control:
            folder=folder/'control';folder.mkdir(exist_ok=True)
            row={'assignment_id':'CONTROL-Q3-NOT-P1-P2-P3','case_id':'CONTROL','payload':payload(CONTROL),'expected':{'estado':'LISTO'}}
            n=run_rows(folder,p,[row],transport)
            events=capture.read_lines(folder/'journal.jsonl');r=next(e['result'] for e in events if e['event']=='result')
            result={'completed':r['status']=='completed','literal_match':bool(r['reference_check'] and r['reference_check']['all_reference_values_match']),
                    'new_inferences':n,'counts_toward_P1_P2_P3':False,'wall_seconds':r['wall_seconds'],'provider_metrics':r['provider_metrics'],
                    'model_pin':p['installed_model'],'ollama_loaded_after':r['ollama_loaded_after'],'thinking_present':r['thinking_present']}
            if not (folder/'result.json').exists():capture.write_new(folder/'result.json',result)
            return result
        result=json.loads((folder/'control/result.json').read_text())
        if not result['completed'] or not result['literal_match']:raise ValueError('Literal integration control failed; no P1 execution.')
        return {'new_inferences':run_rows(folder,p,rows,transport)}


def report(folder):
    folder=Path(folder);plan,p,cases,rows=load(folder)
    events=capture.read_lines(folder/'journal.jsonl');todo=capture.pending(rows,events)
    results=[e['result'] for e in events if e['event']=='result']
    from collections import Counter
    checks=[r['reference_check'] for r in results if r['reference_check'] is not None]
    loaded=[x for r in results for x in r['ollama_loaded_after'].get('models') or [] if x['name']==MODEL]
    original=json.loads((ROOT/'data/mistral/p1-reasoning/result.json').read_text())
    summary={'planned':20,'results':len(results),'not_attempted':len(todo),'completed':sum(r['status']=='completed' for r in results),
             'statuses':dict(Counter(r['status'] for r in results)),'truncated':sum(r['truncated'] for r in results),
             'json_checks':{'with_text':len(checks),'valid_object':sum(c['json_object_valid'] for c in checks),
                'exact_keys':sum(c['exact_keys'] for c in checks),'full_structural_coverage':sum(c['coverage_level']==3 for c in checks),
                'all_reference_values_match':sum(c['all_reference_values_match'] for c in checks)},
             'wall_seconds':summarize.distribution([r['wall_seconds'] for r in results]),
             'reported_eval_count':summarize.distribution([r['provider_metrics']['eval_count'] for r in results]),
             'thinking_present':sum(r['thinking_present'] is True for r in results),
             'ollama_reported_model_allocation_bytes':summarize.distribution([x['size'] for x in loaded]),
             'ollama_reported_vram_allocation_bytes':summarize.distribution([x['size_vram'] for x in loaded]),
             'host_memory_bytes':sorted({r['resources_before']['memory_total_bytes'] for r in results if r['resources_before']['memory_total_bytes'] is not None}),
             'memory_available_bytes':None,'reasoning_tokens':None,'answer_tokens':None,'Q_IA':None}
    return {'version':'qwen3-public-reasoning-evidence-v1','created_at':capture.now(),'source_commit':plan['source_commit'],
            'plan_sha256':cfg.sha(folder/'plan.json'),'journal_sha256':cfg.sha(folder/'journal.jsonl'),
            'provider_replies_sha256':cfg.sha(folder/'provider-replies.jsonl'),'source_sha256':plan['source_sha256'],
            'protocol':p,'summary':summary,'all_assignments_have_results':len(results)==20 and not todo,
            'descriptive_comparison':{'original_locals':original['local_descriptive_comparison'],
                'mistral':original['summary']['json_checks'],'mistral_result_sha256':plan['mistral_result_sha256']},
            'extra_local_control_inferences':2,'additional_candidate_P1_inferences':len(results),
            'original_local_430_changed':False,'remote_api_calls':0,'P2_P3_inference_calls':0,'human_reviews':0,
            'production_model_replaced':False,'catalogue_activated':False,'energy_kwh':None,'emissions_gco2e':None,'complete_cost_eur':None,
            'limitations':['Candidate selected after inspecting original local and Mistral results; not independent final P3.',
              'Architecture, sampling, context and thinking policy differ from originals; output cap 4096 versus original local 512.',
              'Typed JSON reference matches are not semantic equivalence, complete Q_IA or absence of critical errors.',
              'Two literal controls preceded capture, including retired generate JSON; warm state, host load and thermal conditions are not controlled.',
              'Loaded allocation reported by Ollama is not measured physical residency/RSS or available Mac memory.',
              'Ollama reasoning/answer token split is not reported here and is not inferred from text length.',
              'No energy sensor attached; no claim of zero local cost or measured emissions.']}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path)
    a=p.add_mutually_exclusive_group();a.add_argument('--prepare',action='store_true');a.add_argument('--control',action='store_true');a.add_argument('--execute',action='store_true');a.add_argument('--report',action='store_true')
    p.add_argument('--snapshot',type=Path);args=p.parse_args()
    if args.prepare:
        if args.snapshot is None:p.error('--snapshot required')
        result=prepare(args.folder,args.snapshot)
    elif args.control or args.execute:result=execute(args.folder,args.control)
    elif args.report:
        result=report(args.folder);capture.write_new(args.folder/'result.json',result);result=result['summary']
    else:
        _,_,_,rows=load(args.folder);result={'pending':len(capture.pending(rows,capture.read_lines(args.folder/'journal.jsonl'))),'inference_calls':0}
    print(json.dumps(result,ensure_ascii=False,indent=2))
