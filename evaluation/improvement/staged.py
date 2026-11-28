"""Development-only two-stage resolution, retaining every attempt and token count."""
import argparse,asyncio,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
import httpx
from evaluation.improvement.pilot import CASES,MODELS,OPTIONS,now,sha,write,check
from execution import validate_output
ANALYSIS_SYSTEM=('Resuelve el problema paso a paso con los datos aportados. '
                 'Calcula las operaciones necesarias y verifica que los resultados '
                 'cuadran con los totales. En esta etapa explica los cálculos; '
                 'todavía no uses JSON. No añadas datos ni condiciones.')
FINAL_SYSTEM=('Entrega únicamente el objeto JSON que pide el enunciado, sin explicación. '
              'Usa los cálculos del borrador solo si son coherentes con los datos del '
              'enunciado; conserva los decimales cuando proceda.')
async def run(out):
 records=[]
 async with httpx.AsyncClient(base_url='http://127.0.0.1:11434',timeout=110,trust_env=False,follow_redirects=False) as client:
  tags=(await client.get('/api/tags')).raise_for_status().json()['models'];installed={m['name']:m for m in tags}
  for model in MODELS:
   info=(await client.post('/api/show',json={'model':model})).raise_for_status().json()
   if 'cloud' in model or any(x.get(k) for x in (installed[model],info) for k in ('remote_host','remote_model')):raise ValueError('Local model required')
  write(out/'environment.json',{'models':{n:installed[n] for n in MODELS},'options':OPTIONS})
  for case in CASES:
   for model in MODELS:
    draft=None
    for stage in ('analysis','final'):
     rec={'case_id':case['id'],'model':model,'stage':stage,'model_digest':installed[model]['digest'],'started_at':now()};start=time.perf_counter()
     payload={'model':model,'stream':False,'keep_alive':'2m','options':OPTIONS,
              'system':ANALYSIS_SYSTEM if stage=='analysis' else FINAL_SYSTEM,
              'prompt':case['prompt'] if stage=='analysis' else 'Enunciado:\n'+case['prompt']+'\nBorrador de cálculos:\n'+draft}
     if stage=='final':payload['format']='json'
     stop=False
     try:
      async with asyncio.timeout(115):
       data=(await client.post('/api/generate',json=payload)).raise_for_status().json()
       rec.update(response=data.get('response'),tokens=data.get('eval_count'),done_reason=data.get('done_reason'),status='completed')
       final_tags=(await client.get('/api/tags')).raise_for_status().json()['models']
       if next(m for m in final_tags if m['name']==model)['digest']!=rec['model_digest']:raise ValueError('Model changed')
       if stage=='analysis':draft=validate_output(data,'text')
       else:rec['checks']=check(data,case['expected'])
     except (TimeoutError,httpx.TransportError) as e:rec.update(status='failed',reason=type(e).__name__,outcome_unknown=True);stop=True
     except (ValueError,httpx.HTTPStatusError) as e:rec.update(status='invalid',reason=type(e).__name__)
     rec['latency_ms']=round((time.perf_counter()-start)*1000,3);records.append(rec)
     with (out/'attempts.jsonl').open('a') as f:f.write(json.dumps(rec,ensure_ascii=False)+'\n')
     print(json.dumps({k:rec.get(k) for k in ('model','case_id','stage','status','checks','latency_ms')},ensure_ascii=False),flush=True)
     if stop:return
     if stage=='analysis' and rec['status']!='completed':break
 finals=[r for r in records if r['stage']=='final']
 write(out/'summary.json',{'scope':'Development-only sequential follow-up after unsuccessful generic reinforcement; not a final test.',
       'planned_pairs':4,'finals_observed':len(finals),'correct':sum(r.get('checks',{}).get('correct_numeric_values',False) for r in finals),
       'inference_attempts':len(records),'tokens_total':sum(r.get('tokens') or 0 for r in records),
       'plan_sha256':sha(out/'plan.json'),'baseline_run':'pilot_20261128T005631Z',
       'limits':['Prior baseline from same exposed cases; sequential adaptation, not an independent validation.',
                 'Two calls per result; costs and latency must include both stages.',
                 'No automatic adoption; no production, catalogue, P1 or final-test changes.']})
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--execute',action='store_true');args=parser.parse_args()
 from datetime import datetime,timezone
 out=ROOT/'data/improvement'/datetime.now(timezone.utc).strftime('staged_%Y%m%dT%H%M%SZ');out.mkdir(parents=True,exist_ok=False)
 write(out/'plan.json',{'created_at':now(),'script_sha256':sha(Path(__file__)),'material_sha256':sha(Path(__file__).with_name('pilot.py')),
       'case_ids':[c['id'] for c in CASES],'models':MODELS,'analysis_system':ANALYSIS_SYSTEM,'final_system':FINAL_SYSTEM,
       'options':OPTIONS,'max_inferences':8,'purpose':'Follow-up development diagnostic; no automatic acceptance or hypothesis claim.'})
 print(str(out),flush=True)
 if args.execute:asyncio.run(run(out))
