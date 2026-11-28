"""Three-policy development pilot: JSON, caller schema, native calculator agent.

Only local public synthetic requests, no production integration or remote calls.
"""
import argparse,asyncio,json,os,sys,time
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
import httpx
from execution import validate_output
from verification import OutputContract,VerificationError
from answer_agent import answer_with_tools,AnswerPolicy
from evaluation.improvement.pilot import MODELS,now,sha,write
from evaluation.improvement.five_family_checks import same

class CaptureTransport(httpx.AsyncBaseTransport):
    def __init__(self):self.inner=httpx.AsyncHTTPTransport();self.events=[]
    async def handle_async_request(self,request):
        if request.url.host!='127.0.0.1' or request.url.port!=11434:raise ValueError('loopback_required')
        event={'path':request.url.path,'method':request.method,'started_at':now()}
        if request.content:event['request']=json.loads(request.content)
        self.events.append(event)
        try:
            response=await self.inner.handle_async_request(request);await response.aread()
            event.update(http_status=response.status_code,response=json.loads(response.content));return response
        except Exception as e:event['error']=type(e).__name__;raise
    async def aclose(self):await self.inner.aclose()

async def direct(case,model,policy,transport,expected_digest):
    trace={'status':'failed','reason':None,'inference_attempts':0,'input_tokens':0,'output_tokens':0,'outcome_unknown':False,'usage_complete':False}
    async with httpx.AsyncClient(base_url='http://127.0.0.1:11434',timeout=60,trust_env=False,follow_redirects=False,transport=transport) as client:
        try:
            tags=(await client.get('/api/tags')).raise_for_status().json()['models'];entry=next(m for m in tags if m['name']==model)
            info=(await client.post('/api/show',json={'model':model})).raise_for_status().json()
            if entry['digest']!=expected_digest or 'cloud' in model or any(x.get(k) for x in (entry,info) for k in ('remote_host','remote_model')):raise ValueError('local_model_changed')
            trace['model_digest']=entry['digest'];contract=OutputContract(fields=case['fields'])
            payload={'model':model,'prompt':case['prompt'],'stream':False,'keep_alive':'2m',
                'format':'json' if policy=='direct-json' else contract.schema(),
                'options':{'temperature':0,'seed':42,'num_ctx':8192,'num_predict':512}}
            trace['inference_attempts']=1
            data=(await client.post('/api/generate',json=payload)).raise_for_status().json()
            valid=True
            for source,target in [('prompt_eval_count','input_tokens'),('eval_count','output_tokens')]:
                n=data.get(source)
                if type(n) is int and n>=0:trace[target]=n
                else:valid=False
            trace['usage_complete']=valid
            if data.get('done') is not True:trace['outcome_unknown']=True;raise ValueError('incomplete_response')
            text=validate_output(data,'json');answer=json.loads(text)
            tags=(await client.get('/api/tags')).raise_for_status().json()['models']
            if next(m for m in tags if m['name']==model)['digest']!=expected_digest:raise ValueError('model_changed')
            trace['status']='completed';return answer,trace
        except (TimeoutError,httpx.TimeoutException,httpx.TransportError):trace.update(reason='timeout_or_transport',outcome_unknown=True)
        except (ValueError,KeyError,TypeError,httpx.HTTPStatusError):trace['reason']='invalid_or_failed_response'
    return None,trace

async def execute(out,plan):
    records=[];cases={c['id']:c for c in plan['cases']}
    try:
        async with httpx.AsyncClient(base_url='http://127.0.0.1:11434',timeout=10,trust_env=False,follow_redirects=False) as client:
            tags=(await client.get('/api/tags')).raise_for_status().json()['models'];env={m['name']:m for m in tags if m['name'] in MODELS}
            if set(env)!=set(MODELS):raise ValueError('local_models_required')
            for model in MODELS:
                info=(await client.post('/api/show',json={'model':model})).raise_for_status().json()
                if any(x.get(k) for x in (env[model],info) for k in ('remote_host','remote_model')) or 'tools' not in info.get('capabilities',[]):raise ValueError('installed_local_tools_required')
            write(out/'environment.json',env)
        for a in plan['assignments']:
            transport=CaptureTransport();start=time.perf_counter();case=cases[a['case_id']];contract=OutputContract(fields=case['fields'])
            if a['policy']=='calculator-agent':
                answer,trace=await answer_with_tools(case['prompt'],contract,policy=AnswerPolicy(model=a['model']),transport=transport)
            else:answer,trace=await direct(case,a['model'],a['policy'],transport,env[a['model']]['digest'])
            contract_ok=False
            if answer is not None:
                try:contract.validate_answer(answer);contract_ok=True
                except VerificationError:pass
            correct=bool(answer is not None and contract_ok and same(answer,case['expected']))
            record={**a,'answer':answer,'trace':trace,'latency_ms':round((time.perf_counter()-start)*1000,3),
                'contract_valid':contract_ok,'reference_correct':correct,'raw_http':transport.events}
            records.append(record)
            with (out/'attempts.jsonl').open('a') as f:f.write(json.dumps(record,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
            write(out/'summary.json',summarize(plan,records))
            print(json.dumps({**a,'status':trace['status'],'reason':trace['reason'],'contract_valid':contract_ok,'reference_correct':correct,
                'calls':trace['inference_attempts'],'output_tokens':trace['output_tokens'],'latency_ms':record['latency_ms']},ensure_ascii=False),flush=True)
            if trace['outcome_unknown'] or trace.get('model_digest') not in (None,env[a['model']]['digest']):break
    finally:
        s=summarize(plan,records);s['plan_sha256']=sha(out/'plan.json');write(out/'summary.json',s)

def summarize(plan,records):
    policies={}
    for p in ('direct-json','schema-json','calculator-agent'):
        rr=[r for r in records if r['policy']==p]
        policies[p]={'planned':sum(a['policy']==p for a in plan['assignments']),'attempted':len(rr),
          'completed':sum(r['answer'] is not None for r in rr),'contract_valid':sum(r['contract_valid'] for r in rr),
          'reference_correct':sum(r['reference_correct'] for r in rr),'inference_attempts':sum(r['trace']['inference_attempts'] for r in rr),
          'input_tokens_observed':sum(r['trace']['input_tokens'] for r in rr),'output_tokens_observed':sum(r['trace']['output_tokens'] for r in rr),
          'usage_complete':all(r['trace']['usage_complete'] for r in rr),'latency_ms_total':round(sum(r['latency_ms'] for r in rr),3)}
    return {'scope':'Four exposed-family development variants, one seed. No general superiority or semantic-proof claim.',
      'policies':policies,'attempted_results':len(records),'planned_results':len(plan['assignments']),
      'remote_calls':0,'energy_kwh':None,'human_validated':False,'production_changed':False,
      'limits':plan['limits']}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');args=p.parse_args()
    material=Path(__file__).with_name('tool_cases.json');cases=json.loads(material.read_text())['cases'];rows=[]
    policies=['direct-json','schema-json','calculator-agent']
    for i,c in enumerate(cases):
        for j,m in enumerate(MODELS):
            offset=(i+j)%3;order=policies[offset:]+policies[:offset]
            rows.extend({'case_id':c['id'],'model':m,'policy':p} for p in order)
    out=ROOT/'data/improvement'/datetime.now(timezone.utc).strftime('tools_%Y%m%dT%H%M%SZ');out.mkdir(parents=True,exist_ok=False)
    sources=[Path(__file__),material,ROOT/'answer_agent.py',ROOT/'verification.py',ROOT/'evaluation/improvement/five_family_checks.py',ROOT/'evaluation/improvement/pilot.py']
    plan={'created_at':now(),'source_sha256':{str(f.relative_to(ROOT)):sha(f) for f in sources},'cases':cases,'assignments':rows,
      'agent_policy':AnswerPolicy().model_dump(),'options':{'temperature':0,'seed':42,'num_ctx':8192,'num_predict':512},
      'max_inferences':64,'decision_rule':'Evaluate all eight planned results per policy, completed outputs, schema adherence and hidden-reference correctness separately. No automatic production adoption.',
      'limits':['Related development variants, not P1 or final test; one seed and four cases do not establish superiority.',
       'Agent has tools, a different system prompt and API plus multiple turns; policy comparison cannot isolate arithmetic as the sole causal factor.',
       'A receipt establishes arithmetic of the chosen expression, not correctness of its interpretation, units or formula for the task.',
       'No reference answers appear in generation requests. Caller schemas contain only keys and types specified in prompts.',
       'All calls/outputs retained privately for these public synthetic cases; regular agent trace contains metadata only.',
       'No retries outside bounded agent turns, no remote calls or production changes. Unknown inference outcome stops run.',
       'All inference turns count toward latency and tokens. No energy or electricity cost measurement.']}
    write(out/'plan.json',plan);print(str(out),flush=True)
    if args.execute:asyncio.run(execute(out,plan))
