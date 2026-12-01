"""Frozen, public-only Mistral P1 reasoning capture; durable replies and no replay."""
import argparse
import asyncio
from decimal import Decimal, ROUND_CEILING
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from external import execute_provider
from mistral_setup import readiness, check_models, redact_thinking, reserved_eur, CONFIG_PATH, PERIOD
from privacy import inspect_privacy, POLICY_SHA256
from router import RouteRequest
from evaluation.experiment import capture, configuration as cfg, summarize

PROTOCOL=Path(__file__).with_name('mistral-reasoning-protocol.json')
PREPARED=ROOT/'data/experiment/p1_prepared'
LEDGER=ROOT/'data/remote_budget.sqlite'
SOURCES=('external.py','mistral_adapter.py','mistral_setup.py','router.py','privacy.py',
         'evaluation/experiment/capture.py','evaluation/experiment/configuration.py',
         'evaluation/experiment/rubric.py','evaluation/experiment/summarize.py',
         'evaluation/experiment/mistral_characterization.py','evaluation/experiment/mistral-reasoning-protocol.json')
CASE_IDS=[f'P1-R{i:02d}' for i in range(1,21)]


def protocol():
    p=json.loads(PROTOCOL.read_text())
    required={'version':'mistral-public-reasoning-v1','split':'P1','task':'reasoning','case_ids':CASE_IDS,
              'model':'mistral-large-4-0','endpoint':'https://api.eu.mistral.ai/v1/chat/completions',
              'reasoning_effort':'low','temperature':0,'max_tokens':4096,'expected_format':'json',
              'attempt_timeout_seconds':120,'max_attempts_per_assignment':1,'min_interval_seconds':1,
              'custom_system_prompt':None,'tools':False,'retry':False,'fallback':False,
              'project_budget_eur':'5','budget_period':PERIOD}
    if any(p.get(k)!=v for k,v in required.items()):raise ValueError('Unsupported remote protocol; create an explicit amendment.')
    return p


def public_cases(cases):
    selected=sorted((c for c in cases if c.get('task')=='reasoning'),key=lambda c:c['id'])
    if [c['id'] for c in selected]!=CASE_IDS:raise ValueError('Only the twenty original P1 reasoning cases are allowed.')
    for c in selected:
        if c.get('privacy')!='public' or c.get('public_synthetic') is not True:
            raise ValueError('Restricted or non-synthetic material cannot be sent remotely.')
        if c.get('allow_remote') is not False:raise ValueError('Historical local P1 metadata changed.')
        if not isinstance(c.get('expected_json'),dict) or not c['expected_json']:raise ValueError('Missing original reference.')
        if inspect_privacy(c['prompt'],'public',True)['local_only']:raise ValueError('Local privacy detector blocks a prompt.')
    return selected


def request(case):
    # No reference, instruction amendment, field schema, or repaired wording is sent.
    return RouteRequest(prompt=case['prompt'],task='reasoning',privacy='public',allow_remote=True,
                        max_cost=.05,output_tokens=4096,expected_format='json')


def rows_for(cases):
    return [{'assignment_id':c['id']+'-M','case_id':c['id'],
             'request':request(c).model_dump(mode='json')} for c in public_cases(cases)]


def reservation(provider):
    return Decimal(int((provider.input_eur_per_million*provider.input_token_ceiling+
                        provider.output_eur_per_million*4096).to_integral_value(rounding=ROUND_CEILING)))/1000000


def provider_matches(p,config,provider):
    if (config.budget_period!=PERIOD or config.mode!='paid'
        or config.timeout_seconds!=p['attempt_timeout_seconds']
        or provider.protocol!='mistral_chat' or provider.model!=p['model'] or provider.endpoint!=p['endpoint']
        or provider.reasoning_effort!='low' or provider.temperature!=0 or not provider.json_mode
        or provider.output_token_ceiling!=4096 or provider.pricing_kind!='reservation_ceiling'):
        raise ValueError('Provider or financial configuration differs from the reviewed protocol.')
    if reservation(provider)>.05:raise ValueError('Per-request reservation exceeds the frozen request cap.')


def prepare(folder,snapshot):
    p=protocol();local,_,_=capture.load_prepared(PREPARED)
    cases=public_cases(json.loads((PREPARED/'p1.cases.json').read_text())['cases'])
    capture.verify_partition_copy(snapshot,local)  # Hash only; never parse P2/P3 cases.
    config,provider=readiness();provider_matches(p,config,provider)
    if config.budget_eur!=Decimal(p['project_budget_eur']):raise ValueError('Historical characterization protocol has a fixed budget; prepare an explicit amendment for new captures.')
    before=reserved_eur(LEDGER);needed=20*reservation(provider)
    if before+needed>config.budget_eur:raise ValueError('Remaining project budget cannot cover this complete P1 batch.')
    if any(len(c['prompt'].encode())+256>provider.input_token_ceiling for c in cases):raise ValueError('A prompt exceeds the frozen input ceiling.')
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=False)
    capture.write_new(folder/'cases.json',cases);capture.write_new(folder/'assignments.json',rows_for(cases))
    capture.write_new(folder/'protocol.json',p)
    plan={'version':'mistral-reasoning-capture-v1','created_at':capture.now(),
          'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
          'source_sha256':{n:cfg.sha(ROOT/n) for n in SOURCES},
          'artifact_sha256':{n:cfg.sha(folder/n) for n in ('cases.json','assignments.json','protocol.json')},
          'private_config_sha256':cfg.sha(CONFIG_PATH),'provider':provider.model_dump(mode='json'),
          'original_p1_sha256':cfg.sha(PREPARED/'p1.cases.json'),
          'original_p1_journal_sha256':cfg.sha(PREPARED/'capture-journal.jsonl'),
          'rubric_sha256':cfg.sha(PREPARED/'RUBRIC.md'),'privacy_policy_sha256':POLICY_SHA256,
          'assignment_count':20,'case_count':20,'reserved_before_eur':str(before),
          'max_batch_reservation_eur':str(needed),'authorized_project_budget_eur':'5','budget_period':PERIOD,
          'maximum_potential_40_call_extension_reservation_eur':str(40*reservation(provider)),
          'reservation_is_not_invoiced_cost':True,'P2_P3_inference_calls':0,'human_reviews':0,
          'prior_exposure':{'local_generators':'Original P1 responses and diagnostics already examined.',
                            'remote_generator':'One unrelated literal connection control; no prior Mistral P1 responses.',
                            'interpretation':'Development characterization selected after local reasoning failures; not confirmatory P3.'},
          'payload_solutions_included':False,'source_public_flag_preserved':True,
          'captured_thinking':'Omitted explicitly from persisted provider JSON; final text and reported token counts retained.',
          'failure_policy':'One attempt; preserve truncation/invalid text. Unknown outcome, interrupted journal, model drift or HTTP error stops without replay.',
          'catalogue_activated':False}
    capture.write_new(folder/'plan.json',plan)
    return {k:plan[k] for k in ('case_count','reserved_before_eur','max_batch_reservation_eur','maximum_potential_40_call_extension_reservation_eur')}


def load(folder):
    folder=Path(folder);plan=json.loads((folder/'plan.json').read_text())
    if plan.get('version')!='mistral-reasoning-capture-v1' or plan.get('assignment_count')!=20:raise ValueError('Not the frozen P1 Mistral capture.')
    for name,digest in plan['artifact_sha256'].items():
        if Path(name).name!=name or cfg.sha(folder/name)!=digest:raise ValueError('A frozen capture artifact changed.')
    for name,digest in plan['source_sha256'].items():
        if cfg.sha(ROOT/name)!=digest:raise ValueError('Capture source changed; no continuation under this protocol.')
    if set(plan['source_sha256'])!=set(SOURCES):raise ValueError('Incomplete source binding.')
    p=protocol()
    if json.loads((folder/'protocol.json').read_text())!=p or cfg.sha(CONFIG_PATH)!=plan['private_config_sha256']:
        raise ValueError('Protocol or private configuration changed.')
    for name,key in [('p1.cases.json','original_p1_sha256'),('capture-journal.jsonl','original_p1_journal_sha256'),('RUBRIC.md','rubric_sha256')]:
        if cfg.sha(PREPARED/name)!=plan[key]:raise ValueError('Original P1 evidence changed.')
    if plan['privacy_policy_sha256']!=POLICY_SHA256:raise ValueError('Privacy policy changed.')
    cases=json.loads((folder/'cases.json').read_text());rows=json.loads((folder/'assignments.json').read_text())
    originals=public_cases(json.loads((PREPARED/'p1.cases.json').read_text())['cases'])
    if cases!=originals or rows!=rows_for(cases):raise ValueError('Requests differ from original P1 material.')
    return plan,cases,rows


def final_text(data):
    try:
        message=data['choices'][0]['message'];content=message.get('content')
        if message.get('tool_calls'):return None
        if isinstance(content,str):return content
        if isinstance(content,list):
            if any(not isinstance(c,dict) or c.get('type') not in ('text','thinking') for c in content):return None
            if any(c.get('type')=='text' and not isinstance(c.get('text'),str) for c in content):return None
            return ''.join(c['text'] for c in content if c['type']=='text')
    except (KeyError,TypeError,IndexError):pass
    return None


def outcome(row,status,text,execution,raw):
    data=raw[0] if len(raw)==1 and isinstance(raw[0],dict) else None
    choices=data.get('choices') if data else None
    valid_choice=isinstance(choices,list) and len(choices)==1 and isinstance(choices[0],dict)
    finish=choices[0].get('finish_reason') if valid_choice else None
    identity=data.get('model') if data else None
    extracted=final_text(data) if valid_choice else None
    integrity=identity=='mistral-large-4-0'
    terminal=integrity and finish in ('stop','length')
    unknown=bool(execution.get('outcome_unknown')) or not terminal
    completed=status==200 and terminal and finish=='stop' and isinstance(text,str) and bool(text.strip()) and text==extracted
    # Decoded provider text is retained even when the application adapter rejects truncation or JSON.
    response=text if text is not None else extracted
    check=summarize.reference_check(response,row['expected_json']) if isinstance(response,str) and response.strip() and integrity else None
    return {'status':'completed' if completed else 'invalid' if terminal else 'uncertain',
            'http_status':status,'reason':execution.get('reason'),'response':response,'done_reason':finish,
            'reported_model':identity,'protocol_integrity_ok':integrity,'outcome_unknown':unknown,
            'truncated':finish=='length','execution':execution,'provider_reply_count':len(raw),
            'reference_check':check,'Q_IA':None,'energy_kwh':None,'emissions_gco2e':None,
            'actual_invoiced_eur':None,'human_reviews':0}


async def run(folder,limit=20):
    if type(limit) is not int or not 1<=limit<=20:raise ValueError('Limit must be 1..20.')
    folder=Path(folder);plan,cases,rows=load(folder);p=protocol()
    journal=folder/'journal.jsonl';active=ROOT/'data/experiment/active-attempt.json'
    byid={c['id']:c for c in cases}
    with capture.capture_lock():
        remaining=capture.pending(rows,capture.read_lines(journal))
        if not remaining:return {'new_attempts':0,'remaining':0}
        config,provider=readiness();provider_matches(p,config,provider)
        if provider.model_dump(mode='json')!=plan['provider']:raise ValueError('Provider differs from the frozen plan.')
        if reserved_eur(LEDGER)+len(remaining)*reservation(provider)>config.budget_eur:
            raise ValueError('Remaining project budget is insufficient; no calls.')
        availability=check_models()
        capture.append(folder/'availability.jsonl',availability)
        if not availability['available']:raise ValueError('Model unavailable in pinned EU region; no fallback.')
        for i,row in enumerate(remaining[:limit]):
            req=RouteRequest.model_validate(row['request'])
            if inspect_privacy(req.prompt,req.privacy,req.allow_remote)['local_only']:raise ValueError('Privacy gate blocks this request.')
            decision={'id':'mistral-p1-'+uuid4().hex,'selected':{'id':provider.candidate_id},'trace':[]}
            capture.write_new(active,{'assignment_id':row['assignment_id'],'journal':str(journal.resolve()),'created_at':capture.now()})
            capture.append(journal,{'event':'started','assignment_id':row['assignment_id'],'case_id':row['case_id'],
                'created_at':capture.now(),'decision_id':decision['id']})
            raw=[]
            def preserve(data):
                safe=redact_thinking(data)
                capture.append(folder/'provider-replies.jsonl',{'assignment_id':row['assignment_id'],
                    'received_at':capture.now(),'thinking_omitted':True,'payload':safe})
                raw.append(safe)
            text,status=await execute_provider(decision,req,config,provider,LEDGER,capture_payload=preserve)
            result=outcome(byid[row['case_id']],status,text,decision['execution'],raw)
            capture.append(journal,{'event':'result','assignment_id':row['assignment_id'],'case_id':row['case_id'],
                'finished_at':capture.now(),'result':result})
            print(json.dumps({'assignment_id':row['assignment_id'],'status':result['status'],'reason':result['reason']},ensure_ascii=False),flush=True)
            if result['outcome_unknown'] or not result['protocol_integrity_ok']:
                raise ValueError('Uncertain outcome or model drift: stopped without replay; marker retained.')
            active.unlink()
            if status not in (200,502):raise ValueError('HTTP/configuration failure: stopped, no retry.')
            if i+1<min(limit,len(remaining)):await asyncio.sleep(p['min_interval_seconds'])
    return {'new_attempts':min(limit,len(remaining)),'remaining':len(remaining)-min(limit,len(remaining))}


def aggregate(results,planned):
    checks=[r['reference_check'] for r in results if r['reference_check'] is not None]
    completed=[r for r in results if r['status']=='completed']
    breakdown=[r for r in results if r['execution'].get('reasoning_tokens') is not None and r['execution'].get('answer_tokens') is not None]
    from collections import Counter
    return {'planned':planned,'recorded_results':len(results),'not_attempted_or_unresolved':planned-len(results),
            'api_attempts':sum(len(r['execution'].get('attempts',[])) for r in results),
            'completed':len(completed),'statuses':dict(Counter(r['status'] for r in results)),
            'truncated':sum(r['truncated'] for r in results),'unknown_outcomes':sum(r['outcome_unknown'] for r in results),
            'json_checks':{'with_evaluable_text':len(checks),'valid_object':sum(c['json_object_valid'] for c in checks),
              'full_structural_coverage':sum(c['coverage_level']==3 for c in checks),'exact_keys':sum(c['exact_keys'] for c in checks),
              'all_reference_values_match':sum(c['all_reference_values_match'] for c in checks)},
            'latency_ms':summarize.distribution([r['execution'].get('latency_ms') for r in results]),
            'tokens':{'input':summarize.distribution([r['execution'].get('input_tokens') for r in results]),
                     'completion':summarize.distribution([r['execution'].get('output_tokens') for r in results]),
                     'breakdown_reported_count':len(breakdown),
                     'reasoning':summarize.distribution([r['execution'].get('reasoning_tokens') for r in results]),
                     'answer_derived':summarize.distribution([r['execution'].get('answer_tokens') for r in results])},
            'Q_IA':None}


def report(folder):
    folder=Path(folder);plan,cases,assignments=load(folder)
    events=capture.read_lines(folder/'journal.jsonl');pending=capture.pending(assignments,events)
    results={e['case_id']:e['result'] for e in events if e['event']=='result'}
    # Existing P1 capture verification; no P2/P3 case is parsed or generated here.
    _,local_rows,unresolved,_=summarize.evidence_rows(PREPARED)
    if unresolved:raise ValueError('Local comparison journal is unresolved.')
    local_rows=[r for r in local_rows if r['task']=='reasoning']
    comparison={slot:{'planned':20,'results':len([r for r in local_rows if r['generator_slot']==slot]),
        'all_reference_values_match':sum(r['reference_check']['all_reference_values_match'] for r in local_rows if r['generator_slot']==slot),
        'digest':next(a['expected_model_digest'] for a in capture.load_prepared(PREPARED)[1] if a['generator_slot']==slot)} for slot in ('A','B')}
    checks=[{'case_id':c['id'],'previous_development_exposure':c['provenance']['previous_development_exposure'],
        'remote':results.get(c['id'],{}).get('reference_check'),
        'local':{s:next(r['reference_check'] for r in local_rows if r['case_id']==c['id'] and r['generator_slot']==s) for s in ('A','B')}} for c in cases]
    evidence={'version':'mistral-public-reasoning-evidence-v1','created_at':capture.now(),'source_commit':plan['source_commit'],
              'plan_sha256':cfg.sha(folder/'plan.json'),'journal_sha256':cfg.sha(folder/'journal.jsonl'),
              'provider_replies_sha256':cfg.sha(folder/'provider-replies.jsonl') if (folder/'provider-replies.jsonl').exists() else None,
              'source_sha256':plan['source_sha256'],'original_local_p1_journal_sha256':plan['original_p1_journal_sha256'],
              'model':'mistral-large-4-0','endpoint_host':'api.eu.mistral.ai','reasoning_effort':'low','max_tokens':4096,
              'summary':aggregate(list(results.values()),20),'all_assignments_have_results':len(results)==20 and not pending,
              'local_descriptive_comparison':comparison,
              'prior_exposure':{str(b).lower():aggregate([results[c['id']] for c in cases if c['id'] in results and c['provenance']['previous_development_exposure']==b],sum(c['provenance']['previous_development_exposure']==b for c in cases)) for b in (True,False)},
              'api_budget':{'project_limit_eur':'5','period':PERIOD,'reserved_before_batch_eur':plan['reserved_before_eur'],
                  'max_batch_reservation_eur':plan['max_batch_reservation_eur'],'reserved_project_total_eur':str(reserved_eur(LEDGER)),
                  'actual_invoiced_eur':None,'reservation_is_not_cost':True},
              'energy_kwh':None,'emissions_gco2e':None,'Q_IA':None,'human_reviews':0,'P2_P3_inference_calls':0,
              'catalogue_activated':False,'core_local_430_unchanged':True,
              'limitations':[protocol()['comparison_limits'],
                  'Twenty synthetic reasoning cases, five previously exposed during local development; not general quality or final P3.',
                  'P1 extension chosen after inspecting local failures. No new generator-specific prompt repair or selective retries.',
                  'Reference matching is objective typed equality, not semantic equivalence, a full rubric score or human validation.',
                  'No environmental measurements, invoice evidence or remote weight digest. Provider alias/version can change.',
                  'Ordinary remote execution still requires an empirical catalogue binding; this does not activate a routing policy.']}
    return evidence,checks


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path)
    p.add_argument('--prepare',action='store_true');p.add_argument('--snapshot',type=Path)
    p.add_argument('--execute',action='store_true');p.add_argument('--report',action='store_true');p.add_argument('--limit',type=int,default=20)
    a=p.parse_args()
    if sum((a.prepare,a.execute,a.report))>1:p.error('Choose one action.')
    if a.prepare:
        if a.snapshot is None:p.error('--snapshot required')
        print(json.dumps(prepare(a.folder,a.snapshot),ensure_ascii=False,indent=2))
    elif a.execute:print(json.dumps(asyncio.run(run(a.folder,a.limit)),ensure_ascii=False))
    elif a.report:
        result,checks=report(a.folder);capture.write_new(a.folder/'result.json',result)
        capture.write_new(a.folder/'reference-checks.json',checks)
        print(json.dumps(result['summary'],ensure_ascii=False,indent=2))
    else:
        _,_,rows=load(a.folder);print(json.dumps({'pending':len(capture.pending(rows,capture.read_lines(a.folder/'journal.jsonl'))),'network_calls':0}))
