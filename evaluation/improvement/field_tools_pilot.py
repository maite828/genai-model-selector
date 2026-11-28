"""Adaptive development follow-up: numeric fields are bound by calculator, not copied."""
import argparse,asyncio,json,os,sys,time
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
import httpx
from answer_agent import AnswerPolicy
from field_answer_agent import answer_with_bound_fields
from verification import OutputContract
from evaluation.improvement.pilot import MODELS,sha,now,write
from evaluation.improvement.tool_pilot import CaptureTransport
from evaluation.improvement.five_family_checks import same

async def run(out,plan):
    records=[];cases={c['id']:c for c in plan['cases']}
    try:
        async with httpx.AsyncClient(base_url='http://127.0.0.1:11434',timeout=10,trust_env=False,follow_redirects=False) as client:
            tags=(await client.get('/api/tags')).raise_for_status().json()['models'];env={m['name']:m for m in tags if m['name'] in MODELS}
            if set(env)!=set(MODELS):raise ValueError('local_models_required')
        write(out/'environment.json',env)
        for a in plan['assignments']:
            case=cases[a['case_id']];transport=CaptureTransport();start=time.perf_counter()
            answer,trace=await answer_with_bound_fields(case['prompt'],OutputContract(fields=case['fields']),policy=AnswerPolicy(model=a['model']),transport=transport)
            correct=answer is not None and same(answer,case['expected'])
            r={**a,'answer':answer,'trace':trace,'latency_ms':round((time.perf_counter()-start)*1000,3),
                'reference_correct':bool(correct),'raw_http':transport.events}
            records.append(r)
            with (out/'attempts.jsonl').open('a') as f:f.write(json.dumps(r,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
            write(out/'summary.json',summary(plan,records))
            print(json.dumps({**a,'status':trace['status'],'reason':trace['reason'],'reference_correct':bool(correct),
                'calls':trace['inference_attempts'],'output_tokens':trace['output_tokens'],'latency_ms':r['latency_ms']},ensure_ascii=False),flush=True)
            if trace['outcome_unknown'] or trace.get('model_digest') not in (None,env[a['model']]['digest']):break
    finally:
        s=summary(plan,records);s['plan_sha256']=sha(out/'plan.json');write(out/'summary.json',s)

def summary(plan,records):
    return {'scope':'Adaptive follow-up on the same four exposed development cases; not independent confirmation.',
        'planned':len(plan['assignments']),'attempted':len(records),'completed':sum(r['answer'] is not None for r in records),
        'reference_correct':sum(r['reference_correct'] for r in records),'inference_attempts':sum(r['trace']['inference_attempts'] for r in records),
        'input_tokens_observed':sum(r['trace']['input_tokens'] for r in records),'output_tokens_observed':sum(r['trace']['output_tokens'] for r in records),
        'usage_complete':all(r['trace']['usage_complete'] for r in records),'latency_ms_total':round(sum(r['latency_ms'] for r in records),3),
        'remote_calls':0,'energy_kwh':None,'human_validated':False,'production_changed':False,'limits':plan['limits']}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--baseline',type=Path,required=True);args=p.parse_args()
    # Record the completed prior run; never replace its unsuccessful observations.
    prior=json.loads((args.baseline/'summary.json').read_text());assert prior['attempted_results']==24
    cases=json.loads(Path(__file__).with_name('tool_cases.json').read_text())['cases']
    assignments=[{'case_id':c['id'],'model':m,'policy':'field-bound-agent'} for c in cases for m in MODELS]
    out=ROOT/'data/improvement'/datetime.now(timezone.utc).strftime('field_tools_%Y%m%dT%H%M%SZ');out.mkdir(parents=True,exist_ok=False)
    files=[Path(__file__),Path(__file__).with_name('tool_cases.json'),Path(__file__).with_name('tool_pilot.py'),ROOT/'field_answer_agent.py',ROOT/'answer_agent.py',ROOT/'verification.py']
    plan={'created_at':now(),'source_sha256':{str(f.relative_to(ROOT)):sha(f) for f in files},'cases':cases,'assignments':assignments,
        'policy':AnswerPolicy().model_dump(),'max_inferences':48,'prior_run':args.baseline.name,'prior_summary_sha256':sha(args.baseline/'summary.json'),
        'decision_rule':'Compare all eight planned results with frozen references; retain prior results and disclose sequential adaptation. No automatic production adoption.',
        'limits':['Adapted after observing v1 receipt-copying and termination failures on the same cases; not independent validation.',
          'Model proposes expressions; deterministic code fills numeric fields. Wrong formula or route can still be semantically wrong.',
          'No expected values supplied to the generator; contract keys/types come from prompts.',
          'Different execution order and warm/cold states; no causal latency or statistical superiority claim.',
          'All turns/attempts retained, no remote calls, unknown outcome stops run; production and human sheets unchanged.']}
    write(out/'plan.json',plan);print(str(out),flush=True)
    if args.execute:asyncio.run(run(out,plan))
