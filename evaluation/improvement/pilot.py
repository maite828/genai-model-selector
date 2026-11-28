"""Local development comparison; never an unseen final evaluation or a Q score.

Default: freeze a plan only. --execute: eight bounded local inferences.
No generated code is executed and no credentials or remote configuration are read.
"""
import argparse
import asyncio
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import httpx
from execution import validate_output

SYSTEM = ('Resuelve la solicitud con precisión. Utiliza únicamente los datos y condiciones '
          'proporcionados; no añadas requisitos ni hechos. Antes de responder comprueba '
          'internamente los cálculos, las unidades y la coherencia con el total. '
          'Respeta exactamente el formato y las claves solicitados. Entrega solo la '
          'respuesta final, sin explicación de tu comprobación.')
CASES = [
    {'id': 'DEV-I01', 'prompt': 'Dos equipos ficticios tienen 3 y 7 personas, respectivamente. '
     'Sus medias exactas son 4 y 8 puntos en la misma escala. Devuelve solo un objeto JSON '
     'con suma_a, suma_b, suma_total y media_conjunta, como números. Pondera por personas.',
     'expected': {'suma_a': 12, 'suma_b': 56, 'suma_total': 68, 'media_conjunta': 6.8}},
    {'id': 'DEV-I02', 'prompt': 'En un grupo ficticio de 30 personas, 18 hacen pintura, '
     '15 cerámica y 7 ambas actividades. Devuelve solo JSON con solo_pintura, '
     'solo_ceramica y ninguna, como números enteros. Todas las cifras son exactas.',
     'expected': {'solo_pintura': 11, 'solo_ceramica': 8, 'ninguna': 4}},
]
MODELS = ['llama3.2:latest', 'qwen2.5:latest']
OPTIONS = {'num_ctx': 4096, 'num_predict': 512, 'temperature': 0, 'seed': 42}

def now(): return datetime.now(timezone.utc).isoformat()
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path, value): path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n')

def check(data, expected):
    text = validate_output(data, 'json')
    value = json.loads(text)
    # bool is not an integer count; JSON validity alone does not establish correctness.
    return {'valid_json_object': True, 'exact_keys': set(value) == set(expected),
            'correct_numeric_values': set(value) == set(expected) and all(
                type(value[k]) in (int, float) and abs(value[k]-v) <= 1e-9
                for k, v in expected.items())}

async def execute(folder, plan):
    records=[]
    async with httpx.AsyncClient(base_url='http://127.0.0.1:11434', timeout=110,
                                trust_env=False, follow_redirects=False) as client:
        tags=(await client.get('/api/tags')).raise_for_status().json()['models']
        installed={m['name']:m for m in tags}
        for name in MODELS:
            entry=installed[name]
            info=(await client.post('/api/show',json={'model':name})).raise_for_status().json()
            if 'cloud' in name or any(x.get(k) for x in (entry,info) for k in ('remote_host','remote_model')):
                raise ValueError('Local models required')
        write(folder/'environment.json',{'models':{n:installed[n] for n in MODELS},'options':OPTIONS})
        for assignment in plan['assignments']:
            case=next(c for c in CASES if c['id']==assignment['case_id'])
            rec={**assignment,'started_at':now(),'model_digest':installed[assignment['model']]['digest']}
            start=time.perf_counter()
            payload={'model':assignment['model'],'prompt':case['prompt'],'format':'json',
                     'stream':False,'keep_alive':'2m','options':OPTIONS}
            if assignment['policy']=='reinforced-v1': payload['system']=SYSTEM
            unknown=False
            try:
                async with asyncio.timeout(115):
                    data=(await client.post('/api/generate',json=payload)).raise_for_status().json()
                    rec.update(response=data.get('response'),done_reason=data.get('done_reason'),
                               tokens=data.get('eval_count'),status='completed')
                    final=(await client.get('/api/tags')).raise_for_status().json()['models']
                    if next(m for m in final if m['name']==assignment['model'])['digest']!=rec['model_digest']:
                        raise ValueError('Model digest changed')
                    rec['checks']=check(data,case['expected'])
            except (TimeoutError,httpx.TransportError) as error:
                unknown=True;rec.update(status='failed',reason=type(error).__name__,outcome_unknown=True)
            except (ValueError,httpx.HTTPStatusError) as error:
                rec.update(status='invalid',reason=type(error).__name__)
            rec['latency_ms']=round((time.perf_counter()-start)*1000,3)
            records.append(rec)
            with (folder/'attempts.jsonl').open('a') as f:f.write(json.dumps(rec,ensure_ascii=False)+'\n')
            print(json.dumps({k:rec.get(k) for k in ('model','case_id','policy','status','checks','latency_ms')},ensure_ascii=False),flush=True)
            if unknown:break  # HTTP cancellation does not prove inference stopped.
    write(folder/'summary.json',{'scope':'Development only; two exposed variants, no Q or general superiority claim.',
          'completed_assignments':len(records),'planned_assignments':8,
          'policies':{p:{'attempts':sum(r['policy']==p for r in records),
                        'correct':sum(r['policy']==p and r.get('checks',{}).get('correct_numeric_values',False) for r in records)}
                      for p in ('baseline','reinforced-v1')},'plan_sha256':sha(folder/'plan.json'),
          'limitations':plan['limitations']})

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--execute',action='store_true')
    args=parser.parse_args()
    folder=ROOT/'data/improvement'/datetime.now(timezone.utc).strftime('pilot_%Y%m%dT%H%M%SZ')
    folder.mkdir(parents=True,exist_ok=False)
    assignments=[]
    for i,case in enumerate(CASES):
        for j,model in enumerate(MODELS):
            order=['baseline','reinforced-v1'] if (i+j)%2==0 else ['reinforced-v1','baseline']
            assignments.extend({'case_id':case['id'],'model':model,'policy':p} for p in order)
    plan={'created_at':now(),'source_sha256':sha(Path(__file__)),'cases':CASES,'system_candidate':SYSTEM,
          'options':OPTIONS,'assignments':assignments,'decision_rule':'Diagnostic only. No automatic adoption, replacement of baseline or final hypothesis test.',
          'limitations':['Development variants of already exposed P1 families, not unseen test cases.',
                         'One seed and two cases; no statistical inference or model ranking.',
                         'JSON constrained decoding enabled equally in both policies.',
                         'Fixed sequential order, alternating policy order; cold/warm latency is not comparable.',
                         'All attempts retained. No retry, no remote calls, no change to P1, P2, P3 or the production selector.']}
    write(folder/'plan.json',plan)
    print(str(folder),flush=True)
    if args.execute:asyncio.run(execute(folder,plan))
