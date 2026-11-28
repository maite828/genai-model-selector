"""Paired, local-only development diagnostic of the analysis-token budget.

Only the analysis ceiling varies (512/1024). Final JSON ceiling remains 512.
The default freezes the plan; --execute performs at most 16 inferences.
"""
import argparse
import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import httpx
from execution import validate_output
from evaluation.improvement.pilot import CASES, MODELS, OPTIONS, now, sha, write, check
from evaluation.improvement.staged import ANALYSIS_SYSTEM, FINAL_SYSTEM


def assignments():
    rows = []
    for i, case in enumerate(CASES):
        for j, model in enumerate(MODELS):
            limits = (512, 1024) if (i+j) % 2 == 0 else (1024, 512)
            rows.extend({'case_id': case['id'], 'model': model, 'analysis_limit': n} for n in limits)
    return rows


def summarize(plan, records):
    groups = []
    for assignment in plan['assignments']:
        rr = [r for r in records if all(r[k] == assignment[k] for k in assignment)]
        final = next((r for r in rr if r['stage'] == 'final'), None)
        groups.append({**assignment, 'attempts': len(rr),
            'final_completed': bool(final and final['status'] == 'completed'),
            'correct': bool(final and final.get('checks', {}).get('correct_numeric_values')),
            'analysis_truncated': any(r['stage']=='analysis' and r.get('done_reason')=='length' for r in rr),
            'status': 'not_attempted' if not rr else 'correct' if final and final.get('checks',{}).get('correct_numeric_values') else 'incorrect' if final and final['status']=='completed' else 'incomplete',
            'latency_ms': round(sum(r['latency_ms'] for r in rr), 3) if rr else None,
            'input_tokens': sum(r.get('input_tokens') or 0 for r in rr),
            'output_tokens': sum(r.get('output_tokens') or 0 for r in rr)})
    return {'scope': 'Development only, two exposed cases and one seed, not a final test or Q.',
        'groups': groups, 'planned_results': len(groups), 'inference_attempts':len(records),
        'by_budget': {str(n): {'planned':sum(g['analysis_limit']==n for g in groups),
             'attempted':sum(g['analysis_limit']==n and g['attempts']>0 for g in groups),
             'correct':sum(g['analysis_limit']==n and g['correct'] for g in groups),
             'final_completed':sum(g['analysis_limit']==n and g['final_completed'] for g in groups),
             'analysis_truncated':sum(g['analysis_limit']==n and g['analysis_truncated'] for g in groups),
             'output_tokens':sum(g['output_tokens'] for g in groups if g['analysis_limit']==n),
             'input_tokens':sum(g['input_tokens'] for g in groups if g['analysis_limit']==n),
             'latency_ms_total':round(sum(g['latency_ms'] or 0 for g in groups if g['analysis_limit']==n),3)} for n in (512,1024)},
        'energy_kwh':None, 'electricity_cost_eur':None, 'remote_calls':0,
        'limits':plan['limits']}


async def execute(out, plan):
    records = []
    try:
        async with httpx.AsyncClient(base_url='http://127.0.0.1:11434', timeout=110,
                                    trust_env=False, follow_redirects=False) as client:
            tags=(await client.get('/api/tags')).raise_for_status().json()['models']
            installed={m['name']:m for m in tags}
            for model in MODELS:
                info=(await client.post('/api/show', json={'model':model})).raise_for_status().json()
                if 'cloud' in model or any(x.get(k) for x in (installed[model],info) for k in ('remote_host','remote_model')):
                    raise ValueError('Local model required')
            write(out/'environment.json',{'models':{m:installed[m] for m in MODELS}})
            for a in plan['assignments']:
                case=next(c for c in CASES if c['id']==a['case_id'])
                draft=None
                for stage in ('analysis','final'):
                    rec={**a,'stage':stage,'started_at':now(),'model_digest':installed[a['model']]['digest']}
                    start=time.perf_counter()
                    options={**OPTIONS,'num_predict':a['analysis_limit'] if stage=='analysis' else 512}
                    payload={'model':a['model'],'stream':False,'keep_alive':'2m','options':options,
                        'system':ANALYSIS_SYSTEM if stage=='analysis' else FINAL_SYSTEM,
                        'prompt':case['prompt'] if stage=='analysis' else 'Enunciado:\n'+case['prompt']+'\nBorrador de cálculos:\n'+draft}
                    if stage=='final':payload['format']='json'
                    halt=False
                    try:
                        async with asyncio.timeout(115):
                            data=(await client.post('/api/generate',json=payload)).raise_for_status().json()
                            rec.update(response=data.get('response'),done=data.get('done'),done_reason=data.get('done_reason'),
                                input_tokens=data.get('prompt_eval_count'),output_tokens=data.get('eval_count'),
                                provider_durations_ns={k:data.get(k) for k in ('total_duration','load_duration','prompt_eval_duration','eval_duration')})
                            # An unfinished provider may still be consuming resources.
                            if data.get('done') is not True:
                                rec.update(status='invalid',reason='incomplete_response',outcome_unknown=True);halt=True
                            else:
                                final_tags=(await client.get('/api/tags')).raise_for_status().json()['models']
                                if next(m for m in final_tags if m['name']==a['model'])['digest']!=rec['model_digest']:
                                    raise ValueError('model_digest_changed')
                                if stage=='analysis':draft=validate_output(data,'text')
                                else:rec['checks']=check(data,case['expected'])
                                rec['status']='completed'
                    except (TimeoutError,httpx.TransportError) as e:
                        rec.update(status='failed',reason=type(e).__name__,outcome_unknown=True);halt=True
                    except (ValueError,httpx.HTTPStatusError) as e:
                        rec.update(status='invalid',reason=str(e) if isinstance(e,ValueError) else 'provider_http_error')
                    finally:
                        rec['latency_ms']=round((time.perf_counter()-start)*1000,3)
                        records.append(rec)
                        with (out/'attempts.jsonl').open('a') as f:
                            f.write(json.dumps(rec,ensure_ascii=False)+'\n');f.flush()
                        print(json.dumps({k:rec.get(k) for k in ('model','case_id','analysis_limit','stage','status','done_reason','checks','output_tokens','latency_ms')},ensure_ascii=False),flush=True)
                    if halt:return
                    if stage=='analysis' and rec['status']!='completed':break
    finally:
        summary=summarize(plan,records);summary['plan_sha256']=sha(out/'plan.json')
        write(out/'summary.json',summary)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');args=p.parse_args()
    out=ROOT/'data/improvement'/datetime.now(timezone.utc).strftime('token_budget_%Y%m%dT%H%M%SZ');out.mkdir(parents=True,exist_ok=False)
    plan={'created_at':now(),'source_sha256':{n:sha(Path(__file__).with_name(n)) for n in ('token_budget.py','pilot.py','staged.py')},
          'cases':CASES,'models':MODELS,'assignments':assignments(),'options_fixed':{k:v for k,v in OPTIONS.items() if k!='num_predict'},
          'analysis_limits':[512,1024],'final_limit':512,'analysis_system':ANALYSIS_SYSTEM,'final_system':FINAL_SYSTEM,
          'max_inferences':16,'attempt_timeout_seconds':115,'http_timeout_seconds':110,
          'decision_rule':'Diagnostic only: compare completed correct results over all four planned results per budget, truncation and total resources. No automatic production adoption or claim of general improvement.',
          'limits':['Two exposed development variants, same seed, no independent validation or statistical claim.',
                    'Budget order alternated, but one run per condition and no complete randomization.',
                    'Both stages count toward tokens and latency; no sensor capture or energy/cost estimate.',
                    'All attempted results retained. No retries or remote calls. Timeout/unfinished response stops the run.',
                    'No modifications to production, catalogue, P1, human sheets or final test.']}
    write(out/'plan.json',plan);print(str(out),flush=True)
    if args.execute:asyncio.run(execute(out,plan))
