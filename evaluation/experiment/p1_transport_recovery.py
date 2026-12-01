"""One disclosed infrastructure recovery; never regrade a received answer.

The v4 parent stopped on HTTP 520 after 105 attempts. Its journals stay intact.
Only that no-content terminal failure and the fifteen unsent requests are queued.
There is no second recovery, result selection or retry of malformed model output.
"""
import argparse
import asyncio
import json
from pathlib import Path
import subprocess
from uuid import uuid4
from evaluation.experiment import p1_single_judge as parent, capture, configuration as cfg, grade_open
from external import execute_provider
from mistral_setup import CONFIG_PATH,reserved_eur,redact_thinking

VERSION='mistral-open-quality-v4-transport-recovery-v1'
ROOT=parent.ROOT
SOURCE=ROOT/'data/mistral/p1-open-quality-v4-single'
FOLDER=ROOT/'data/mistral/p1-open-quality-v4-transport-recovery'


def known_terminal_520(result):
    e=result.get('execution',{})
    return (result.get('status')==502 and result.get('response') is None
            and result.get('outcome_unknown') is False and e.get('outcome_unknown') is False
            and e.get('reason')=='provider_http_error' and e.get('http_status')==520)


def records(events,expected,*,allow_parent_error=False):
    started=set();finished={}
    for event in events:
        key=event['blind_id']
        if key not in expected:raise ValueError('Unexpected recovery identity.')
        if event['event']=='started' and key not in started:started.add(key)
        elif event['event']=='result' and key in started and key not in finished:
            value=event['result']
            if value['outcome_unknown'] or (not value['integrity_ok'] and not (allow_parent_error and known_terminal_520(value))):raise ValueError('Uncertain/integrity failure; no recovery or replay.')
            finished[key]=value
        else:raise ValueError('Duplicate or unordered recovery event.')
    if started-set(finished):raise ValueError('Started request has no terminal record; no replay.')
    return finished


def parent_state():
    plan=parent.load(SOURCE,recorded=True)
    if list(SOURCE.glob('active-*.json')):raise ValueError('Unresolved parent marker.')
    group=json.loads((SOURCE/'payloads.json').read_text())['P1'];expected={r['key'] for r in group}
    events=records(capture.read_lines(SOURCE/'p1-journal.jsonl'),expected,allow_parent_error=True)
    failures=[key for key,v in events.items() if known_terminal_520(v)]
    if len(events)!=105 or failures!=['P1-102']:raise ValueError('Recovery is limited to this recorded stop.')
    if any(r['key']=='P1-102' for r in capture.read_lines(SOURCE/'provider-replies.jsonl')):raise ValueError('Failed request has a received payload; do not regrade.')
    if not parent.gate(SOURCE)['passed']:raise ValueError('Original strict control gate required.')
    queue=[r for r in group if r['key'] not in events or r['key'] in failures]
    if len(queue)!=16:raise ValueError('Expected one transport recovery and fifteen unsent requests.')
    return plan,group,events,queue


def prepare():
    original,_,_,queue=parent_state();config,p=parent.provider()
    if p.model_dump(mode='json')!=original['provider']:raise ValueError('Judge configuration differs.')
    paths=[SOURCE/n for n in ('plan.json','p1-journal.jsonl','control-journal.jsonl','provider-replies.jsonl','packets.json','mapping.json','payloads.json')]
    paths+=[ROOT/name for name in parent.SOURCES]+[Path(__file__)]
    plan={'version':VERSION,'created_at':capture.now(),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
          'source_sha256':{str(p.relative_to(ROOT)):cfg.sha(p) for p in paths},'config_sha256':cfg.sha(CONFIG_PATH),
          'queue':queue,'provider':p.model_dump(mode='json'),'maximum_calls':16,'transport_recovery_calls':1,
          'never_attempted_calls':15,'maximum_additional_reservation_eur':str(16*parent.CAP),
          'reserved_before_eur':str(reserved_eur(ROOT/'data/remote_budget.sqlite')),
          'amendment':'After a terminal HTTP 520 with no response/payload and no unknown outcome, retain the failed attempt and allow exactly one new attempt for P1-102. Send the fifteen never-attempted requests once. No other received/invalid answer is retried, no second recovery is allowed, and all model settings, payloads, rubric and controls remain fixed.',
          'human_reviews':0,'new_generator_calls':0,'P2_P3_calls':0,
          'limitations':original['limitations']+['Operational recovery was fixed after observing a provider HTTP 520; parent attempt and reservation are retained.']}
    FOLDER.mkdir(parents=True,exist_ok=False);capture.write_new(FOLDER/'plan.json',plan);return plan


def load():
    plan=json.loads((FOLDER/'plan.json').read_text())
    if plan['version']!=VERSION or cfg.sha(CONFIG_PATH)!=plan['config_sha256']:raise ValueError('Recovery plan/configuration changed.')
    for name,h in plan['source_sha256'].items():
        if cfg.sha(ROOT/name)!=h:raise ValueError('Recovery source changed: '+name)
    original,_,_,queue=parent_state()
    if plan['queue']!=queue or plan['provider']!=original['provider'] or plan['maximum_calls']!=16:raise ValueError('Recovery queue/options changed.')
    return plan


async def run(*,executor=execute_provider):
    plan=load()
    if list(FOLDER.glob('active-*.json')):raise ValueError('Unresolved recovery attempt; no replay.')
    journal=FOLDER/'p1-journal.jsonl';expected={r['key'] for r in plan['queue']}
    previous=records(capture.read_lines(journal),expected)
    queue=[r for r in plan['queue'] if r['key'] not in previous]
    config,p=parent.provider()
    if p.model_dump(mode='json')!=plan['provider']:raise ValueError('Recovery model/options changed.')
    packets={r['id']:r for r in json.loads((SOURCE/'packets.json').read_text())};stopped=False
    async def worker():
        nonlocal stopped
        while queue and not stopped:
            entry=queue.pop(0);key=entry['key'];row=packets[entry['id']]
            decision={'id':'judge4-recovery-'+uuid4().hex,'trace':[],'selected':{'id':p.candidate_id}};raw=[]
            marker=FOLDER/('active-'+key+'.json');capture.write_new(marker,{'key':key,'decision_id':decision['id'],'started_at':capture.now()})
            capture.append(journal,{'event':'started','blind_id':key,'created_at':capture.now()})
            def preserve(payload):
                safe=redact_thinking(payload);raw.append(safe);capture.append(FOLDER/'provider-replies.jsonl',{'key':key,'payload':safe,'received_at':capture.now()})
            try:
                request=parent.JudgeRequest(prompt=entry['text'],privacy='public',allow_remote=True,max_cost=float(parent.CAP),expected_format='json')
                answer,status=await executor(decision,request,config,p,ROOT/'data/remote_budget.sqlite',capture_payload=preserve)
            except BaseException:stopped=True;raise
            ex=decision['execution'];unknown=ex.get('outcome_unknown',False);integrity=len(raw)==1 and raw[0].get('model')==p.model
            assessments={row['id']:parent.grade_records.unrated(None,'provider_or_batch_failure')};parse_error=None
            if status==200 and integrity:
                try:assessments=parent.parse(answer,row)
                except ValueError:parse_error='invalid_envelope_or_identity'
            result={'status':status,'execution':ex,'response':answer,'assessments':assessments,'outcome_unknown':unknown,'integrity_ok':integrity,'parse_error':parse_error}
            capture.append(journal,{'event':'result','blind_id':key,'finished_at':capture.now(),'result':result})
            print('RECOVERY',key,status,'rated',sum(a['Q_IA'] is not None for a in assessments.values()),flush=True)
            if unknown or not integrity or ex.get('reason')=='provider_http_error':stopped=True
            if not unknown and (not raw or integrity):marker.unlink()
    with capture.capture_lock():outcomes=await asyncio.gather(worker(),worker(),return_exceptions=True)
    if stopped or any(isinstance(v,BaseException) for v in outcomes):raise ValueError('Recovery stopped; no further recovery or replay.')
    return len(queue)


def report():
    plan=load();original,group,inherited,queue=parent_state()
    new=records(capture.read_lines(FOLDER/'p1-journal.jsonl'),{r['key'] for r in queue})
    if len(new)!=16:raise ValueError('Recovery incomplete.')
    combined={**inherited,**new};mapping=json.loads((SOURCE/'mapping.json').read_text());byid={r['id']:r['key'] for r in group}
    scores={identity:combined[key]['assessments'][identity] for identity,key in byid.items()}
    rows=[{**m,'attempted':True,'Q_IA':scores[m['blind_id']]['Q_IA'],'verdict':scores[m['blind_id']]['scores'],'eligibility_issues':scores[m['blind_id']]['eligibility_issues']} for m in mapping]
    result={'version':VERSION,'created_at':capture.now(),'source_commit':plan['source_commit'],'source_sha256':plan['source_sha256'],
            'plan_sha256':cfg.sha(FOLDER/'plan.json'),'control_summary':parent.gate(SOURCE),'completed':True,
            'summary':grade_open.aggregate(rows),'models':{slot:{t:grade_open.aggregate([r for r in rows if r['generator_slot']==slot and r['task']==t]) for t in grade_open.FAMILIES} for slot in ('A','B')},
            'api_calls_P1':121,'unique_P1_answers_attempted':120,'control_api_calls':12,'transport_failure_attempts_retained':1,
            'transport_recovery_calls':1,'recovery_amendment':plan['amendment'],'reserved_project_total_eur':str(reserved_eur(ROOT/'data/remote_budget.sqlite')),
            'project_limit_eur':None,'human_reviews':0,'new_generator_calls':0,'P2_P3_calls':0,'catalogue_activated':False,'limitations':plan['limitations']}
    return result,rows,combined


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['prepare','run','report']);a=p.parse_args()
    if a.action=='prepare':r=prepare();print(json.dumps({'maximum_calls':r['maximum_calls'],'maximum_additional_reservation_eur':r['maximum_additional_reservation_eur']}))
    else:
        if a.action=='run':asyncio.run(run())
        r,rows,_=report();capture.write_new(FOLDER/'result.json',r);capture.write_new(FOLDER/'grades.json',rows);print(json.dumps(r['summary']))
