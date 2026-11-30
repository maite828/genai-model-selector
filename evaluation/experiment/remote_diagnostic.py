"""Six fixed synthetic Groq Free controls with existing budget and quota guards."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import sys
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from external import load_external,blockers,execute_provider
from catalogue import CATALOGUE
from groq_setup import read_key
from router import RouteRequest
from evaluation.experiment import capture,configuration as cfg
from evaluation.experiment.summarize import reference_check
from evaluation.experiment.calculator_diagnostic import new_controls
from verification import OutputContract


def prepare(folder):
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=False)
    capture.write_new(folder/'cases.json',new_controls())
    plan={'version':'groq-diagnostic-v1','created_at':capture.now(),
        'purpose':'Standalone public synthetic characterization, not selector execution or a bound empirical catalogue.',
        'cases':6,'max_api_attempts':6,'formal_P1_P2_P3_calls':0,
        'selection':'The same six numerical synthetic controls used for the local calculator diagnostic; no independent holdout claim.',
        'provider_config_sha256':cfg.sha(ROOT/'data/groq.external.json'),
        'baseline_journal_sha256':cfg.sha(ROOT/'data/experiment/p1_prepared/capture-journal.jsonl'),
        'source_sha256':{n:cfg.sha(ROOT/n) for n in ('external.py','evaluation/experiment/remote_diagnostic.py')},
        'cases_sha256':cfg.sha(folder/'cases.json'),'output_tokens':512,
        'guards':'Unchanged free-only/zero-budget allowlist, user Free confirmation expiry and persistent shared quota. No quota reset, paid mode, fallback or automatic replay.',
        'comparison_limit':'Different provider/model and reasoning budget; no isolated causal or speed comparison.'}
    capture.write_new(folder/'plan.json',plan);return plan


async def execute(folder):
    folder=Path(folder);plan=json.loads((folder/'plan.json').read_text())
    if (folder/'journal.jsonl').exists():raise ValueError('No replay of diagnostic.')
    for name,digest in plan['source_sha256'].items():
        if cfg.sha(ROOT/name)!=digest:raise ValueError('Source changed.')
    if cfg.sha(ROOT/'data/groq.external.json')!=plan['provider_config_sha256'] or cfg.sha(folder/'cases.json')!=plan['cases_sha256']:raise ValueError('Inputs changed.')
    config=load_external(ROOT/'data/groq.external.json')
    if config.mode!='free_only' or config.budget_eur!=0:raise ValueError('Only the authorized Free mode is supported.')
    provider=next(p for p in config.providers if p.id=='groq-free')
    os.environ[provider.key_env]=read_key()
    # Reuse provider/financial readiness only. This is explicitly not a production
    # selector invocation and cannot bypass its empirical catalogue requirement.
    reasons=blockers(config,CATALOGUE,provider,connection_test=True)
    if reasons:raise ValueError('Diagnostic blocked: '+','.join(reasons))
    capture.write_new(folder/'start.json',{'created_at':capture.now(),'environment':capture.environment(),
        'model':provider.model,'confirmation_unchanged':True,'budget_eur':0,
        'limits':[config.free_daily_limit,config.free_total_limit,config.free_min_interval_seconds]})
    rows=[]
    for i,case in enumerate(json.loads((folder/'cases.json').read_text())):
        if i:await asyncio.sleep(config.free_min_interval_seconds+1)
        reasons=blockers(config,CATALOGUE,provider,connection_test=True)
        if reasons:raise ValueError('Readiness expired: '+','.join(reasons))
        request=RouteRequest(prompt=case['prompt'],task='reasoning',privacy='public',allow_remote=True,
            max_cost=0,output_tokens=512,expected_format='json',output_contract=OutputContract(fields=case['fields']))
        decision={'id':'diagnostic-'+uuid4().hex,'trace':[],'selected':{'id':provider.candidate_id}}
        capture.append(folder/'journal.jsonl',{'event':'started','case_id':case['id'],'created_at':capture.now()})
        raw=[]
        text,status=await execute_provider(decision,request,config,provider,ROOT/'data/remote_budget.sqlite',capture_payload=raw.append)
        row={'case_id':case['id'],'status':status,'response':text,'raw':raw,
             'execution':decision['execution'],'reference_check':reference_check(text,case['expected']) if text else None}
        capture.append(folder/'journal.jsonl',{'event':'result','row':row});rows.append(row)
        print(case['id'],status,decision['execution']['reason'],flush=True)
        if status!=200:break
    result={'created_at':capture.now(),'planned_controls':6,'results':len(rows),
        'successful':sum(r['status']==200 for r in rows),'full_reference_matches':sum(bool(r['reference_check'] and r['reference_check']['all_reference_values_match']) for r in rows),
        'api_attempts':sum(len(r['execution']['attempts']) for r in rows),
        'plan_sha256':cfg.sha(folder/'plan.json'),'journal_sha256':cfg.sha(folder/'journal.jsonl'),
        'model':provider.model,'quota_changed':False,'free_confirmation_refreshed':False,
        'api_mode':'free_only','authorized_budget_eur':0,'catalogue_updated':False,
        'formal_P1_P2_P3_calls':0,'human_reviews':0,'independent_holdout':False}
    capture.write_new(folder/'result.json',result);return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path);p.add_argument('--execute',action='store_true');a=p.parse_args()
    print(json.dumps(asyncio.run(execute(a.folder)) if a.execute else prepare(a.folder),ensure_ascii=False,indent=2))
