"""Five-family local development comparison; no production or final-test changes."""
import argparse,asyncio,json,os,shutil,sys,time
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
import httpx
from execution import validate_output
from evaluation.improvement.pilot import MODELS,OPTIONS,now,sha,write
from evaluation.improvement.staged import ANALYSIS_SYSTEM,FINAL_SYSTEM
TEXT_FINAL=('Entrega únicamente la respuesta que pide el enunciado, respetando su formato y longitud. '
            'Usa el borrador solo si es coherente con los datos originales. No incluyas el borrador '
            'ni explicaciones exteriores. No añadas datos o condiciones.')

def summary(plan,records):
 groups=[]
 for a in plan['assignments']:
  rr=[r for r in records if all(r[k]==a[k] for k in a)]
  final=next((r for r in rr if r['stage']=='final'),None)
  groups.append({**a,'attempts':len(rr),'final_completed':bool(final and final['status']=='completed'),
   'final_text_available':bool(final and isinstance(final.get('response'),str) and final['response'].strip()),
   'final_truncated':bool(final and final.get('done_reason')=='length'),
   'analysis_truncated':any(r['stage']=='analysis' and r.get('done_reason')=='length' for r in rr),
   'output_tokens':sum(r.get('output_tokens') or 0 for r in rr),
   'input_tokens':sum(r.get('input_tokens') or 0 for r in rr),
   'latency_ms':round(sum(r['latency_ms'] for r in rr),3) if rr else None,
   'quality_validation':'pending' if final else 'no_final_response'})
 return {'scope':'Exploratory development, two synthetic variants per family, not final test or validated Q.',
  'planned_results':len(groups),'inference_attempts':len(records),'groups':groups,
  'policies':{p:{'planned':sum(g['policy']==p for g in groups),
   'attempted':sum(g['policy']==p and g['attempts']>0 for g in groups),
   'final_completed':sum(g['policy']==p and g['final_completed'] for g in groups),
   'analysis_truncated':sum(g['policy']==p and g['analysis_truncated'] for g in groups),
   'final_truncated':sum(g['policy']==p and g['final_truncated'] for g in groups),
   'output_tokens':sum(g['output_tokens'] for g in groups if g['policy']==p),
   'input_tokens':sum(g['input_tokens'] for g in groups if g['policy']==p),
   'latency_ms_total':round(sum(g['latency_ms'] or 0 for g in groups if g['policy']==p),3)} for p in ('direct','staged-1024')},
  'remote_calls':0,'energy_kwh':None,'human_validated':False,'production_changed':False}

async def execute(out,plan):
 records=[];cases={c['id']:c for c in plan['cases']}
 try:
  async with httpx.AsyncClient(base_url='http://127.0.0.1:11434',timeout=110,trust_env=False,follow_redirects=False) as client:
   tags=(await client.get('/api/tags')).raise_for_status().json()['models'];installed={m['name']:m for m in tags}
   for m in MODELS:
    info=(await client.post('/api/show',json={'model':m})).raise_for_status().json()
    if 'cloud' in m or any(x.get(k) for x in (installed[m],info) for k in ('remote_host','remote_model')):raise ValueError('local_model_required')
   write(out/'environment.json',{'models':{m:installed[m] for m in MODELS}})
   for a in plan['assignments']:
    case=cases[a['case_id']];draft=None
    for stage in (('final',) if a['policy']=='direct' else ('analysis','final')):
     rec={**a,'stage':stage,'started_at':now(),'model_digest':installed[a['model']]['digest']};start=time.perf_counter()
     payload={'model':a['model'],'prompt':case['prompt'],'stream':False,'keep_alive':'2m',
       'options':{**OPTIONS,'num_predict':1024 if stage=='analysis' else 512}}
     if stage=='analysis':payload['system']=ANALYSIS_SYSTEM
     elif a['policy']=='staged-1024':
      payload['system']=FINAL_SYSTEM if case['format']=='json' else TEXT_FINAL
      payload['prompt']='Enunciado:\n'+case['prompt']+'\nBorrador de trabajo:\n'+draft
     if stage=='final' and case['format']=='json':payload['format']='json'
     halt=False
     try:
      async with asyncio.timeout(115):
       data=(await client.post('/api/generate',json=payload)).raise_for_status().json()
       rec.update(response=data.get('response'),done=data.get('done'),done_reason=data.get('done_reason'),
        input_tokens=data.get('prompt_eval_count'),output_tokens=data.get('eval_count'),
        provider_durations_ns={k:data.get(k) for k in ('total_duration','load_duration','prompt_eval_duration','eval_duration')})
       if data.get('done') is not True:
        rec.update(status='invalid',reason='incomplete_response',outcome_unknown=True);halt=True
       else:
        after=(await client.get('/api/tags')).raise_for_status().json()['models']
        if next(m for m in after if m['name']==a['model'])['digest']!=rec['model_digest']:
         rec.update(status='invalid',reason='model_digest_changed');halt=True
        else:
         text=validate_output(data,'text' if stage=='analysis' else case['format'])
         if stage=='analysis':draft=text
         rec['status']='completed'
     except (TimeoutError,httpx.TransportError) as e:
      rec.update(status='failed',reason=type(e).__name__,outcome_unknown=True);halt=True
     except (ValueError,httpx.HTTPStatusError) as e:
      rec.update(status='invalid',reason=str(e) if isinstance(e,ValueError) else 'provider_http_error')
     finally:
      rec['latency_ms']=round((time.perf_counter()-start)*1000,3);records.append(rec)
      with (out/'attempts.jsonl').open('a') as f:f.write(json.dumps(rec,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
      write(out/'capture_summary.json',summary(plan,records))
      print(json.dumps({k:rec.get(k) for k in ('case_id','model','policy','stage','status','done_reason','output_tokens','latency_ms')},ensure_ascii=False),flush=True)
     if halt:return
     if stage=='analysis' and rec['status']!='completed':break
 finally:
  s=summary(plan,records);s['plan_sha256']=sha(out/'plan.json');write(out/'capture_summary.json',s)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');args=p.parse_args()
 material=Path(__file__).with_name('five_family_cases.json');cases=json.loads(material.read_text())['cases']
 assert Counter(c['task'] for c in cases)=={'knowledge':2,'reasoning':2,'code':2,'summary':2,'writing':2}
 rows=[]
 for i,c in enumerate(cases):
  for j,m in enumerate(MODELS):
   order=('direct','staged-1024') if (i+j)%2==0 else ('staged-1024','direct')
   rows.extend({'case_id':c['id'],'task':c['task'],'model':m,'policy':policy} for policy in order)
 out=ROOT/'data/improvement'/datetime.now(timezone.utc).strftime('five_families_%Y%m%dT%H%M%SZ');out.mkdir(parents=True,exist_ok=False)
 rubric=ROOT/'evaluation/calibration/RUBRIC.md';shutil.copyfile(material,out/material.name);shutil.copyfile(rubric,out/'RUBRIC_frozen.md')
 plan={'created_at':now(),'source_sha256':{str(f.relative_to(ROOT)):sha(f) for f in (Path(__file__),material,rubric,Path(__file__).with_name('pilot.py'),Path(__file__).with_name('staged.py'))},
  'cases':cases,'assignments':rows,'models':MODELS,'options':OPTIONS,'analysis_limit':1024,'final_limit':512,
  'analysis_system':ANALYSIS_SYSTEM,'json_final_system':FINAL_SYSTEM,'text_final_system':TEXT_FINAL,'max_inferences':60,
  'decision_rule':'Keep direct execution unless a broader frozen development comparison justifies a change. No automatic adoption based on these ten variants; inspect semantic fidelity and objective tests separately, count all 20 planned results per policy and report paired available responses.',
  'evaluation':'JSON validity and strict reference correctness separate; six code fixtures per case in isolated Docker, never host execution. Text: original four-dimension rubric with explicit AI review, no human validation inferred. Word counts by spaces excluding isolated list markers. No retrospective test additions.',
  'limits':['Two cases per family, single seed, synthetic variants related to known P1 patterns, not independent final evidence.',
   'Policy order alternated within case/model, sequential runs with cold/warm effects; no causal latency claim.',
   'Candidate differs in two-stage execution and extra analysis budget; this is policy comparison, not isolation of token-budget effect.',
   'No reference answers supplied in generation requests. Both stages count toward resource use.',
   'No retries, no remote calls, no production or catalogue changes, no human sheets modified; unfinished/unknown provider stops run.']}
 write(out/'plan.json',plan);print(str(out),flush=True)
 if args.execute:asyncio.run(execute(out,plan))
