"""Frozen development comparison of five already-installed generators.

Ten public cases per model, one recorded warmup per model; no model/config changes.
"""
import argparse,asyncio,json,os,random,shutil,subprocess,sys,time
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
import httpx
from execution import validate_output
from evaluation.improvement.pilot import write,sha,now
OPTIONS={'temperature':0,'seed':42,'num_ctx':4096,'num_predict':512}
MODELS=['llama3.2:latest','qwen2.5:latest','gemma3:latest','mistral:latest','llama3.1:latest']

def summarize(plan,records):
 models={}
 for name in plan['model_order']:
  rr=[r for r in records if r['model']==name and r['stage']=='final'];warm=[r for r in records if r['model']==name and r['stage']=='warmup']
  models[name]={'planned':10,'attempted':len(rr),'completed':sum(r['status']=='completed' for r in rr),
    'truncated':sum(r.get('done_reason')=='length' for r in rr),
    'input_tokens_observed':sum(r.get('input_tokens') or 0 for r in rr),'output_tokens_observed':sum(r.get('output_tokens') or 0 for r in rr),
    'latency_ms_total':round(sum(r['latency_ms'] for r in rr),3),'warmups_recorded':len(warm),'content_evaluation':'pending'}
 return {'scope':'Development comparison only: two exposed cases per family, one seed, no final-test or general superiority claim.',
  'planned_results':50,'attempted_results':sum(r['stage']=='final' for r in records),'local_inference_attempts':len(records),
  'models':models,'remote_inference_calls':0,'production_changed':False,'human_validated':False,'energy_kwh':None}

async def run(out,plan):
 records=[];expected={m['name']:m['local_digest'] for m in plan['inventory']['models']}
 try:
  async with httpx.AsyncClient(base_url='http://127.0.0.1:11434',timeout=90,trust_env=False,follow_redirects=False) as client:
   version=(await client.get('/api/version')).raise_for_status().json()['version']
   if version!=plan['inventory']['ollama_version']:raise ValueError('service_version_changed')
   for model in plan['model_order']:
    tags=(await client.get('/api/tags')).raise_for_status().json()['models'];entry=next(m for m in tags if m['name']==model)
    info=(await client.post('/api/show',json={'model':model})).raise_for_status().json()
    if entry['digest']!=expected[model] or any(x.get(k) for x in (entry,info) for k in ('remote_host','remote_model')):raise ValueError('local_model_changed')
    cases=[{'id':'WARMUP','task':'control','format':'json','prompt':'Devuelve solo este objeto JSON: {"estado":"LISTO"}.'}]+plan['cases']
    for case in cases:
     stage='warmup' if case['id']=='WARMUP' else 'final';start=time.perf_counter()
     payload={'model':model,'prompt':case['prompt'],'stream':False,'keep_alive':'2m',
       'options':{**OPTIONS,'num_predict':32 if stage=='warmup' else 512}}
     if case['format']=='json':payload['format']='json'
     r={'model':model,'case_id':case['id'],'task':case['task'],'stage':stage,'status':'failed','started_at':now(),
        'model_digest':entry['digest'],'ollama_version':version,'outcome_unknown':False};halt=False
     try:
      async with asyncio.timeout(95):
       data=(await client.post('/api/generate',json=payload)).raise_for_status().json()
       r.update(response=data.get('response'),done=data.get('done'),done_reason=data.get('done_reason'),
          input_tokens=data.get('prompt_eval_count'),output_tokens=data.get('eval_count'),
          provider_durations_ns={k:data.get(k) for k in ('total_duration','load_duration','prompt_eval_duration','eval_duration')})
       if data.get('done') is not True:r.update(reason='incomplete_response',outcome_unknown=True);halt=True
       else:
        text=validate_output(data,case['format']);r['status']='completed'
       after=(await client.get('/api/tags')).raise_for_status().json()['models']
       service=(await client.get('/api/version')).raise_for_status().json()['version']
       if next(m for m in after if m['name']==model)['digest']!=entry['digest'] or service!=version:
        r.update(status='invalid',reason='model_or_service_changed');halt=True
       r['runner_snapshot']=(await client.get('/api/ps')).raise_for_status().json()
     except (TimeoutError,httpx.TransportError) as e:r.update(reason=type(e).__name__,outcome_unknown=True);halt=True
     except (ValueError,KeyError,TypeError,httpx.HTTPStatusError) as e:r.update(status='invalid',reason=str(e) if isinstance(e,ValueError) else type(e).__name__)
     r['latency_ms']=round((time.perf_counter()-start)*1000,3);records.append(r)
     with (out/'attempts.jsonl').open('a') as f:f.write(json.dumps(r,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
     write(out/'capture_summary.json',summarize(plan,records))
     print(json.dumps({k:r.get(k) for k in ('model','case_id','stage','status','done_reason','output_tokens','latency_ms')},ensure_ascii=False),flush=True)
     if halt:return
 finally:
  s=summarize(plan,records);s['plan_sha256']=sha(out/'plan.json');write(out/'capture_summary.json',s)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--inventory',type=Path,required=True);args=p.parse_args()
 inv=json.loads((args.inventory/'inventory.json').read_text());assert {m['name'] for m in inv['models']}==set(MODELS)
 exception=json.loads((args.inventory/'gemma3.local_integrity.json').read_text())
 for m in inv['models']:
  if m['name']=='gemma3:latest':assert exception['all_local_layers_match'] and exception['local_manifest_sha256']==m['local_digest']
  else:assert m['weights_match'] and m['template_matches'] and m['system_matches'] and m['manifest_matches']
 material=ROOT/'evaluation/improvement/five_family_cases.json';cases=json.loads(material.read_text())['cases'];assert len(cases)==10
 model_order=MODELS.copy();random.Random(20261128).shuffle(model_order)
 out=ROOT/'data/selection'/datetime.now(timezone.utc).strftime('compare_%Y%m%dT%H%M%SZ');out.mkdir(parents=True,exist_ok=False)
 rubric=ROOT/'evaluation/calibration/RUBRIC.md';shutil.copyfile(material,out/material.name);shutil.copyfile(rubric,out/'RUBRIC_frozen.md')
 image=json.loads(subprocess.check_output(['docker','image','inspect','python:3.12-slim'],text=True))[0]['Id']
 sources=[Path(__file__),Path(__file__).with_name('checks.py'),material,rubric,ROOT/'execution.py',ROOT/'evaluation/calibration/code_checks.py']
 plan={'created_at':now(),'base_git_commit':subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
  'source_sha256':{str(f.relative_to(ROOT)):sha(f) for f in sources},'cases':cases,'model_order':model_order,'inventory':inv,
  'inventory_sha256':sha(args.inventory/'inventory.json'),'gemma_local_integrity':exception,'options':OPTIONS,
  'warmup_max_output_tokens':32,'planned_warmups':5,'planned_results':50,'max_inferences':55,'docker_image_id':image,
  'decision_rule':'Shortlist for further characterization only; no automatic bindings/catalogue changes. Compare completion, strict JSON references, original code fixtures/contracts, and four-dimension AI quality proposals plus latency. No success claim from valid format alone.',
  'evaluation_rules':['Rubric and references frozen before generation. No reference values or fixtures supplied in inference prompts.',
   'Safe builtin Python annotations accepted; executed source unchanged. Unsupported constructs remain unchecked, not functional zeros.',
   'Three distinguishable marked/labelled points count even inline; a descriptive initial heading need not be on a separate line.',
   'Compound coverage anchors require all parts; omissions lower coverage, contradictions fidelity. Numeric JSON equivalence uses absolute tolerance 1e-9 and rejects bool as a count.',
   'All measured attempts and five warmups retained; warmups are not scored and their resource use is reported separately.'],
  'limits':['Ten exposed synthetic development variants, two per family, one seed; not P1 calibration or final test.',
   'One seeded shuffled model order, ten fixed cases per model after one warmup; cold/warm, thermal and outside load are not fully controlled.',
   'Current Gemma latest upstream differs from installed digest and old digest lookup was unavailable. Its full local manifest/layers are internally consistent; no upgrade is performed.',
   'Generators compared uniformly; lack of native tool support does not exclude a model from generation. The analyzer is a separate role.',
   'No retries or remote inference. Unknown provider outcome or version/digest drift stops run. Model availability, not output quality, is checked before running.',
   'AI review is not blinded or independent human validation; no original human sheets modified, no metrics loaded into the selector.',
   'No energy/electricity measurement or assumption that local execution is free.']}
 write(out/'plan.json',plan);print(str(out),flush=True)
 if args.execute:asyncio.run(run(out,plan))
