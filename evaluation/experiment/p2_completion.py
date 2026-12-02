"""Join original P2 evidence and freeze the predeclared diagnostic and bounds.

No capture, judge dispatch, P1 refitting or P3 release occurs in this module.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
from catalogue import TASKS
from evaluation.experiment import p2_quality as base,p2_abstention as amended
from evaluation.experiment import capture,configuration as cfg,grade_open,code_quality,reasoning_quality,p1_completion

VERSION='P2-quality-diagnostic-v1'
PUBLIC=base.ROOT/'evaluation/evidence/p2-quality.json'


def diagnostic(cells,p1,limit=.15):
    out={}
    for task in TASKS:
        models={};reasons=[]
        for slot in ('A','B'):
            now=cells[slot][task];old=p1.get(slot,{}).get(task,{})
            previous=old.get('Q_IA_mean');current=now['Q_IA_mean']
            delta=current-previous if current is not None and previous is not None else None
            issues=[]
            if now['rated']!=5:issues.append('fewer_than_five_scored')
            if previous is None:issues.append('missing_P1_profile')
            if delta is not None and abs(delta)>limit:issues.append('absolute_difference_over_0.15')
            models[slot]={'P1_n':old.get('rated',0),'P2_n':now['rated'],'P1_mean':previous,
                          'P2_mean':current,'difference':delta,'issues':issues}
            reasons.extend(slot+':'+issue for issue in issues)
        out[task]={'enabled_for_P3':not reasons,'reasons':reasons,'models':models}
    return out


def normalization(cases,catalogue):
    bounds={}
    for task in TASKS:
        rows=[c for c in cases if c['task']==task]
        if len(rows)!=5:raise ValueError('Five P2 requests per family required.')
        values={k:[] for k in ('quality','cost')}
        for model in catalogue['models']:
            for case in rows:
                q=model['quality'][task];rate=model['eur_per_1k']
                if any(type(n) not in (int,float) or not math.isfinite(n) for n in (q,rate)):raise ValueError('Unknown active metric.')
                values['quality'].append(q)
                values['cost'].append(rate*(max(1,math.ceil(len(case['prompt'])/4))+512)/1000)
        if len(values['quality'])!=10:raise ValueError('Two generators required.')
        bounds[task]={metric:{'min':min(v),'max':max(v),'n':len(v)} for metric,v in values.items()}
    return bounds


def local_grades(folder):
    folder=Path(folder);base.load(folder)
    packets=json.loads((folder/'local-packets.json').read_text())
    annotations={n:{r['assignment_id']:r for r in json.loads((folder/(n+'-annotations.json')).read_text())} for n in ('code','reasoning')}
    contracts={r['assignment_id']:r for r in json.loads((folder/'code-contracts.json').read_text())}
    events=capture.read_lines(folder/'code-journal.jsonl')
    started=[e['assignment_id'] for e in events if e['event']=='started']
    results=[e for e in events if e['event']=='result'];fixtures={e['assignment_id']:e['result'] for e in results}
    code_ids={r['assignment_id'] for r in packets if r['case']['task']=='code'}
    if len(results)!=10 or len(started)!=10 or set(started)!=code_ids or set(fixtures)!=code_ids:raise ValueError('Code checks incomplete or duplicated.')
    if json.loads((folder/'harness-controls.json').read_text())['passed'] is not True:raise ValueError('Harness control failed.')
    rows=[]
    for p in packets:
        task=p['case']['task'];key=p['assignment_id']
        if hashlib.sha256(p['response'].encode()).hexdigest()!=p['response_sha256']:raise ValueError('Original answer differs.')
        annotation=annotations[task][key]
        value=code_quality.assess({**p,'fixture_result':fixtures[key]},annotation,contracts[key]) if task=='code' else reasoning_quality.assess(p,annotation)
        rows.append({'assignment_id':key,'response_sha256':p['response_sha256'],'generator_slot':p['generator_slot'],
                     'task':task,'semantic_group':p['case']['semantic_group'],'attempted':True,
                     'assessor':'objective_checks_and_Codex_AI_inspection','human_review':False,**value})
    if len(rows)!=20:raise ValueError('Twenty local grades required.')
    return rows


def report(folder=base.FOLDER):
    folder=Path(folder);amended.load(folder)
    controls=amended.gate(folder)
    if not controls['passed']:raise ValueError('Judge controls failed.')
    packets={r['id']:r for r in json.loads((folder/'packets.json').read_text())}
    mapping=json.loads((folder/'mapping.json').read_text())
    entries={r['key']:r['id'] for r in json.loads((folder/'payloads.json').read_text())['P2']}
    events=capture.read_lines(folder/'p2-journal.jsonl')
    if list(folder.glob('active-*.json')) or grade_open.pending([{'blind_id':key} for key in entries],events):raise ValueError('Open assessment incomplete or unresolved.')
    results=[e for e in events if e['event']=='result']
    if len(results)!=30:raise ValueError('Exactly thirty original open attempts required.')
    assessments={}
    for event in results:
        key=entries[event['blind_id']];r=event['result']
        if r['status']==200 and r['integrity_ok'] and not r['outcome_unknown']:
            value=amended.assess(r['response'],packets[key])
        else:value=r['assessments'][key]
        assessments[key]=value
    rows=local_grades(folder)
    for identity in mapping:
        value=assessments[identity['blind_id']]
        rows.append({**identity,'attempted':True,'Q_IA':value['Q_IA'],'verdict':value['scores'],
            'eligibility_issues':value['eligibility_issues'],'judge_evidence':value,
            'assessor':'Mistral_v4_with_objective_checks','human_review':False})
    if len(rows)!=50 or len({r['assignment_id'] for r in rows})!=50:raise ValueError('Fifty distinct P2 originals required.')
    p1=p1_completion.selected();cells={s:{t:grade_open.aggregate([r for r in rows if r['generator_slot']==s and r['task']==t]) for t in TASKS} for s in ('A','B')}
    protocol=json.loads((base.ROOT/'evaluation/experiment/p2-protocol.json').read_text())
    cat=json.loads((base.ROOT/'config/catalogue.empirical.json').read_text())
    cases=json.loads((base.ROOT/'data/experiment/current/p2.cases.json').read_text())['cases']
    sources=[folder/n for n in ('plan.json','abstention-amendment.json','packets.json','mapping.json','local-packets.json',
        'control-journal.jsonl','p2-journal.jsonl','provider-replies.jsonl','code-journal.jsonl','harness-controls.json',
        'code-annotations.json','code-contracts.json','reasoning-annotations.json')]
    sources.extend([Path(__file__),Path(amended.__file__),base.ROOT/'config/catalogue.empirical.json',
        base.ROOT/'evaluation/experiment/p2-protocol.json',base.ROOT/'data/experiment/current/p2.cases.json',
        base.ROOT/'data/experiment/post-P1/P2/capture-journal.jsonl'])
    summary=grade_open.aggregate(rows)
    result={'version':VERSION,'created_at':capture.now(),'split':'P2','summary':summary,'models':cells,
        'diagnostic':diagnostic(cells,p1['models'],protocol['diagnostic']['absolute_family_mean_difference_limit']),
        'normalization':normalization(cases,cat),'normalization_method':protocol['normalization_for_later_P3'],
        'frozen_rules':{k:protocol[k] for k in ('main_profile','minimum_reference_quality','request_budget_eur','comparators_for_later_P3','hypotheses')},
        'control_summary':controls,'strict_control_summary':json.loads((folder/'abstention-amendment.json').read_text())['strict_control_summary'],
        'source_sha256':{str(p.relative_to(base.ROOT)):cfg.sha(p) for p in sources},
        'grading_plan_source_sha256':json.loads((folder/'plan.json').read_text())['source_sha256'],
        'freeze_sha256':json.loads((folder/'plan.json').read_text())['freeze_sha256'],
        'capture_journal_sha256':cfg.sha(base.ROOT/'data/experiment/post-P1/P2/capture-journal.jsonl'),
        'assessment_pass_complete':True,'P2_quality_complete':summary['rated']==50,
        'aggregation_source_commit':base.subprocess.check_output(['git','rev-parse','HEAD'],cwd=base.ROOT,text=True).strip(),'P1_profiles_refitted':False,'new_generator_calls':0,
        'judge_control_calls':12,'open_judge_calls':30,'new_control_retries':0,'generated_code_runs':10,
        'trusted_harness_runs':2,'human_reviews':0,'P3_released':False,
        'reserved_eur':str(base.reserved_eur(base.ROOT/'data/remote_budget.sqlite')),'actual_invoiced_eur':None,
        'limitations':['Five cases per family are a conservative diagnostic, not precise calibration.',
            'AI grading is not independent human validation; local inspection was not blind.',
            'Control-011 null clarity schema accommodation is disclosed, with original strict result retained.',
            'Code fixtures do not prove full-domain correctness; additional contract defects are AI static inspection.',
            'P1 references are unchanged; improved as well as worsened absolute differences over 0.15 disable a family.',
            'Bounds are computed as declared, including ineligible rows, without using observed P2 quality.',
            'Quality min-max across two models can make equal-weight WSM coincide with B1; positive savings are not guaranteed.',
            'Economic costs are scenario estimates, not measured AC electricity or comparable emissions.',
            'P3 cases have not been opened and P3 remains blocked pending a separately verified release.']}
    return result,rows


def export(folder=base.FOLDER):
    folder=Path(folder);result,rows=report(folder)
    capture.write_new(folder/'grades.json',rows)
    result['grades_sha256']=cfg.sha(folder/'grades.json')
    capture.write_new(folder/'result.json',result)
    capture.write_new(PUBLIC,result)
    return result


def public_status(*,root=base.ROOT):
    root=Path(root);path=root/'evaluation/evidence/p2-quality.json'
    if not path.exists():return None
    try:
        r=json.loads(path.read_text())
        if r['version']!=VERSION or r['P3_released'] is not False:raise ValueError('Unknown result.')
        if json.loads((root/'data/experiment/post-P1/P2-quality/result.json').read_text())!=r:raise ValueError('Public and private receipts differ.')
        for n,h in {**r['source_sha256'],**r['grading_plan_source_sha256']}.items():
            p=(root/n).resolve()
            if not p.is_relative_to(root.resolve()) or cfg.sha(p)!=h:raise ValueError('Quality source differs.')
        if cfg.sha(root/'data/experiment/post-P1/P2-quality/grades.json')!=r['grades_sha256']:raise ValueError('Grades differ.')
        return {'rated':r['summary']['rated'],'unrated':r['summary']['unrated'],
                'disabled_families':[t for t,v in r['diagnostic'].items() if not v['enabled_for_P3']],
                'bounds_frozen':True,'P3_released':False,'human_reviews':0}
    except (OSError,ValueError,TypeError,KeyError):return None


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('action',choices=['local','report','export']);a=p.parse_args()
    r=local_grades(base.FOLDER) if a.action=='local' else export() if a.action=='export' else report()[0]
    print(json.dumps(r if a.action=='local' else {k:r[k] for k in ('summary','diagnostic','normalization','P3_released')},ensure_ascii=False))
