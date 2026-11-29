"""Pin local generator configuration and prepare P1 assignments; no inference API."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import httpx

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE_URL='http://127.0.0.1:11434'
CONFIG=HERE/'local-protocol.v1.json'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_protocol(path=CONFIG):
    protocol=json.loads(Path(path).read_text())
    # This version is a concrete pin, not a permissive provider config.
    if protocol.get('version')!='local-characterization-pin-v1' or protocol.get('endpoint')!=BASE_URL:
        raise ValueError('Unsupported protocol or non-loopback endpoint.')
    if protocol['allowed_splits']!=['P1'] or protocol['remote_enabled'] is not False:
        raise ValueError('This preparation supports local P1 only.')
    models=protocol['generators']
    if len(models)!=2 or len({m['slot'] for m in models})!=2 or len({m['name'] for m in models})!=2:
        raise ValueError('Exactly two distinct generators required.')
    for model in models:
        if model['name'] not in ('llama3.2:latest','qwen2.5:latest') or len(model['digest'])!=64 or any(c not in '0123456789abcdef' for c in model['digest']):
            raise ValueError('Invalid generator pin.')
    if protocol['generation']!={'api':'/api/generate','stream':False,'keep_alive':'5m','options':{'num_ctx':4096,'num_predict':512,'temperature':0,'seed':42},'json_mode':'only_cases_with_expected_json','custom_system_prompt':None,'attempt_timeout_seconds':120,'max_attempts_per_assignment':1,'additional_warmup_inferences':0}:
        raise ValueError('Generation policy changed; create an explicit new protocol version.')
    return protocol


def observe(protocol,transport=None):
    """Read metadata only. Never call /generate, /chat, /pull, /create or delete."""
    with httpx.Client(base_url=BASE_URL,timeout=15,trust_env=False,follow_redirects=False,transport=transport) as c:
        service=c.get('/api/version').raise_for_status().json()['version']
        tags=c.get('/api/tags').raise_for_status().json()['models']
        observed=[]
        if service!=protocol['ollama_version']:raise ValueError('Ollama version differs from pin.')
        for pin in protocol['generators']:
            entry=next((m for m in tags if m.get('name')==pin['name']),None)
            if entry is None or entry.get('digest')!=pin['digest']:raise ValueError('Missing or changed generator: '+pin['name'])
            info=c.post('/api/show',json={'model':pin['name']}).raise_for_status().json()
            if any(obj.get(k) for obj in (entry,info) for k in ('remote_host','remote_model')):
                raise ValueError('Cloud-backed model prohibited.')
            if entry.get('details',{}).get('quantization_level')!=pin['quantization']:
                raise ValueError('Quantization differs from pin.')
            for field in ('template','system','parameters'):
                if hashlib.sha256(info.get(field,'').encode()).hexdigest()!=pin[field+'_sha256']:
                    raise ValueError('Changed model '+field)
            observed.append({'slot':pin['slot'],'name':pin['name'],'digest':entry['digest'],'quantization':pin['quantization'],
                             'model_bytes':entry.get('size'),'capabilities':info.get('capabilities',[]),'local_metadata_verified':True})
        # Detect tag/version changes during metadata inspection as well.
        after=c.get('/api/tags').raise_for_status().json()['models']
        if any(next((m.get('digest') for m in after if m.get('name')==p['name']),None)!=p['digest'] for p in protocol['generators']):
            raise ValueError('Model changed during inspection.')
        if c.get('/api/version').raise_for_status().json()['version']!=service:raise ValueError('Service changed during inspection.')
    return {'observed_at':datetime.now(timezone.utc).isoformat(),'ollama_version':service,'models':observed,
            'inference_calls':0,'metadata_only':True,'not_a_global_network_audit':True}


def assignments(protocol,cases):
    if len(cases)!=100 or any(not c['id'].startswith('P1-') for c in cases):raise ValueError('Only the 100-case P1 material is supported.')
    rows=[]
    # Alternate A/B first position for successive cases, with fixed case order.
    ordered=sorted(cases,key=lambda c:c['id'])
    for i,case in enumerate(ordered):
        models=protocol['generators'] if i%2==0 else list(reversed(protocol['generators']))
        if case['allow_remote'] is not False or case['privacy']!='public':raise ValueError('Material is not local public P1.')
        for model in models:
            payload={'model':model['name'],'prompt':case['prompt'],'stream':False,'keep_alive':protocol['generation']['keep_alive'],
                     'options':dict(protocol['generation']['options'])}
            if 'expected_json' in case:payload['format']='json'
            rows.append({'assignment_id':case['id']+'-'+model['slot'],'case_id':case['id'],'generator_slot':model['slot'],
                         'expected_model_digest':model['digest'],'status':'not_executed','payload':payload})
    return rows


def prepare(destination, *, config_path=CONFIG, snapshot=None, observation=None):
    protocol=load_protocol(config_path)
    commitment=json.loads((ROOT/'evaluation/evidence/partitions-commitment.json').read_text())
    cases_path=HERE/'p1.cases.json';rubric_path=HERE/'RUBRIC.md'
    if sha(cases_path)!=protocol['material_sha256']['p1.cases.json'] or sha(rubric_path)!=protocol['material_sha256']['RUBRIC.md']:
        raise ValueError('P1 material or rubric changed.')
    if sha(ROOT/'evaluation/evidence/partitions-commitment.json')!=protocol['material_sha256']['partitions-commitment.json']:
        raise ValueError('Partition commitment changed.')
    if commitment['file_sha256']['p1.cases.json']!=sha(cases_path):raise ValueError('P1 differs from partition commitment.')
    # Read only the local commitment and P1; verify P2/P3 bytes by streaming hash,
    # without loading their prompts or references into the preparation routine.
    if snapshot is None:raise ValueError('Local material snapshot required.')
    snapshot=Path(snapshot)
    local=json.loads((snapshot/'commitment.json').read_text())
    if local['file_sha256']!=commitment['file_sha256']:raise ValueError('Local and public commitments differ.')
    for name,digest in local['file_sha256'].items():
        if Path(name).name!=name or sha(snapshot/name)!=digest:raise ValueError('Local snapshot changed: '+name)
    data=json.loads(cases_path.read_text());rows=assignments(protocol,data['cases'])
    destination=Path(destination);destination.mkdir(parents=True,exist_ok=False)
    for p in (Path(config_path),cases_path,rubric_path):(destination/p.name).write_bytes(p.read_bytes())
    requests=destination/'P1_assignments_NOT_EXECUTED.jsonl'
    requests.write_text(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in rows))
    blockers=['actual_material_and_rubric_review_pending','semantic_group_review_pending','formal_protocol_not_approved','formal_capture_runner_pending']
    if observation is None:blockers.append('live_model_metadata_not_checked')
    else:
        if observation.get('inference_calls')!=0 or observation.get('ollama_version')!=protocol['ollama_version']:
            raise ValueError('Invalid metadata observation.')
        (destination/'metadata-observation.json').write_text(json.dumps(observation,ensure_ascii=False,indent=2)+'\n')
    manifest={'version':'p1-capture-preparation-v1','created_at':datetime.now(timezone.utc).isoformat(),'config_sha256':sha(config_path),
              'assignment_count':len(rows),'case_count':100,'formal_execution_allowed':False,'blockers':blockers,'inference_calls':0,
              'generation_policy_technically_pinned':True,'human_review_completed':False,'P3_loaded_as_cases':False,
              'P3_content_bytes_hashed_only':True,'script_sha256':sha(__file__),
              'artifact_sha256':{p.name:sha(p) for p in sorted(destination.iterdir()) if p.is_file()}}
    (destination/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    return manifest


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--observe',action='store_true',help='Check installed metadata; no inference.')
    p.add_argument('--prepare',type=Path,help='New directory for P1-only plan.')
    p.add_argument('--snapshot',type=Path,help='Local committed material directory.')
    a=p.parse_args();protocol=load_protocol();observation=observe(protocol) if a.observe else None
    if a.prepare:print(json.dumps(prepare(a.prepare,snapshot=a.snapshot,observation=observation),ensure_ascii=False,indent=2))
    elif observation:print(json.dumps(observation,ensure_ascii=False,indent=2))
    else:print(json.dumps({'state':'configuration_only','inference_calls':0,'config_sha256':sha(CONFIG)}))
