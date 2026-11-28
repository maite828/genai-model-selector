"""Read-only local inference canaries: API route, JSON mode and language.

The default freezes a plan. --execute makes 24 bounded local generations.
No model downloads, configuration edits, remote inference or production changes.
"""
import argparse,asyncio,json,os,sys,time
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
import httpx
from execution import validate_output
from evaluation.improvement.pilot import MODELS,write,sha,now
from evaluation.improvement.five_family_checks import same
CASES=[
 {'id':'CONTROL-LITERAL','language':'es','prompt':'Devuelve exactamente este objeto JSON, sin texto adicional: {"value":17}.','expected':{'value':17}},
 {'id':'CONTROL-ADDITION','language':'es','prompt':'Calcula 2 + 2. Devuelve solo un objeto JSON con la clave value y el resultado como numero.','expected':{'value':4}},
 {'id':'WEIGHTED-ES','language':'es','prompt':'Un grupo de 5 personas tiene una media exacta de 7 puntos y otro de 3 personas tiene una media exacta de 9 puntos. Calcula la suma total de puntos y la media conjunta de las 8 personas, ponderando por personas. Devuelve solo JSON con total y mean, como numeros.','expected':{'total':62,'mean':7.75}},
 {'id':'WEIGHTED-EN','language':'en','prompt':'A group of 5 people has an exact mean of 7 points and another group of 3 people has an exact mean of 9 points. Calculate the total sum of points and the combined mean of all 8 people, weighted by people. Return only JSON with total and mean, as numbers.','expected':{'total':62,'mean':7.75}}
]
CONDITIONS=['generate-json','chat-json','generate-unconstrained']
OPTIONS={'temperature':0,'seed':42,'num_ctx':4096,'num_predict':256}

def summary(plan,records):
 return {'planned':len(plan['assignments']),'attempted':len(records),
  'by_condition':{c:{'planned':sum(a['condition']==c for a in plan['assignments']),
   'attempted':sum(r['condition']==c for r in records),
   'completed':sum(r['condition']==c and r['provider_completed'] for r in records),
   'json_valid':sum(r['condition']==c and r['json_valid'] for r in records),
   'reference_correct':sum(r['condition']==c and r['reference_correct'] for r in records)} for c in CONDITIONS},
  'remote_inference_calls':0,'models_or_configuration_changed':False,'human_validation':False,
  'limits':plan['limits']}

async def run(out,plan):
 records=[];cases={c['id']:c for c in plan['cases']}
 try:
  async with httpx.AsyncClient(base_url='http://127.0.0.1:11434',timeout=60,trust_env=False,follow_redirects=False) as client:
   tags=(await client.get('/api/tags')).raise_for_status().json()['models'];installed={m['name']:m for m in tags}
   for name in MODELS:
    info=(await client.post('/api/show',json={'model':name})).raise_for_status().json()
    if 'cloud' in name or any(x.get(k) for x in (installed[name],info) for k in ('remote_host','remote_model')):raise ValueError('local_required')
   write(out/'environment.json',{'version':(await client.get('/api/version')).raise_for_status().json(),'models':{m:installed[m] for m in MODELS}})
   for a in plan['assignments']:
    case=cases[a['case_id']];condition=a['condition'];payload={'model':a['model'],'stream':False,'keep_alive':'2m','options':OPTIONS}
    if condition=='chat-json':endpoint='/api/chat';payload['messages']=[{'role':'user','content':case['prompt']}]
    else:endpoint='/api/generate';payload['prompt']=case['prompt']
    if condition!='generate-unconstrained':payload['format']='json'
    record={**a,'request':payload,'endpoint':endpoint,'started_at':now(),'provider_completed':False,'json_valid':False,'reference_correct':False,'outcome_unknown':False};start=time.perf_counter();stop=False
    try:
     async with asyncio.timeout(65):
      data=(await client.post(endpoint,json=payload)).raise_for_status().json();record['response_data']=data
      text=data.get('message',{}).get('content') if condition=='chat-json' else data.get('response')
      record['response_text']=text;record['provider_completed']=data.get('done') is True and data.get('done_reason')=='stop'
      if data.get('done') is not True:record['outcome_unknown']=True;stop=True
      # Syntax and semantic comparison are separate from provider completion.
      try:
       validate_output({'done':True,'done_reason':'stop','response':text},'json');value=json.loads(text)
       record['json_valid']=True;record['reference_correct']=record['provider_completed'] and same(value,case['expected'])
      except ValueError:record['validation_reason']='invalid_json_object'
      after=(await client.get('/api/tags')).raise_for_status().json()['models']
      if next(m for m in after if m['name']==a['model'])['digest']!=installed[a['model']]['digest']:
       record['validation_reason']='model_digest_changed';record['reference_correct']=False;stop=True
      ps=(await client.get('/api/ps')).raise_for_status().json()
      record['runner_snapshot']=ps
    except (TimeoutError,httpx.TransportError) as error:
     record.update(error=type(error).__name__,outcome_unknown=True);stop=True
    except (ValueError,KeyError,TypeError,httpx.HTTPStatusError) as error:record['error']=type(error).__name__
    record['latency_ms']=round((time.perf_counter()-start)*1000,3);records.append(record)
    with (out/'attempts.jsonl').open('a') as f:f.write(json.dumps(record,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
    write(out/'summary.json',summary(plan,records))
    print(json.dumps({**a,'provider_completed':record['provider_completed'],'json_valid':record['json_valid'],'reference_correct':record['reference_correct'],'latency_ms':record['latency_ms']},ensure_ascii=False),flush=True)
    if stop:break
 finally:
  s=summary(plan,records);s['plan_sha256']=sha(out/'plan.json');write(out/'summary.json',s)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');args=p.parse_args()
 assignments=[]
 for model in MODELS:
  for i,case in enumerate(CASES):
   order=CONDITIONS[i%3:]+CONDITIONS[:i%3]
   assignments.extend({'model':model,'case_id':case['id'],'language':case['language'],'condition':c} for c in order)
 out=ROOT/'data/audit'/datetime.now(timezone.utc).strftime('canaries_%Y%m%dT%H%M%SZ');out.mkdir(parents=True,exist_ok=False)
 plan={'created_at':now(),'source_sha256':{str(f.relative_to(ROOT)):sha(f) for f in [Path(__file__),ROOT/'execution.py',ROOT/'evaluation/improvement/five_family_checks.py']},
  'models':MODELS,'cases':CASES,'assignments':assignments,'options':OPTIONS,'max_inferences':24,
  'decision_rule':'Diagnostic only. Compare controlled routes/format/language; do not change models, prompts or production after observing outputs in this run.',
  'limits':['Four development canaries, one seed, not a representative quality calibration or final test.',
   'The literal control includes the exact expected literal by design; arithmetic references are withheld.',
   'All prompts ask for JSON; unconstrained means the API format field is absent, not that the task changes.',
   'English and Spanish weighted cases have the same values, outputs and explicit eight-person total; generation can still vary.',
   'Sequential model-grouped execution with rotating condition order, cold/warm effects uncontrolled.',
   'No remote inference, downloads, parameter/model edits or retries; unknown inference outcome stops the run.']}
 write(out/'plan.json',plan);print(str(out),flush=True)
 if args.execute:asyncio.run(run(out,plan))
