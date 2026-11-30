"""Technical evidence for the objective/AI design, never a human approval record."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from evaluation.experiment import configuration as cfg,partitions
HERE=Path(__file__).resolve().parent
METHOD_ID='objective-ai-v1'
FILES={'arithmetic':'data/experiment/current/arithmetic-reference-checks.json','arithmetic_source':'data/experiment/current/arithmetic-reference-check.py','clusters':'data/experiment/current/semantic-clusters.json','judge_plan':'data/experiment/judge_controls/plan.json','judge_journal':'data/experiment/judge_controls/journal.jsonl','judge_result':'data/experiment/judge_controls/result.json'}
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def bindings(protocol,root):
    return {**protocol['material_sha256'],'local-protocol.json':sha(root/'evaluation/experiment/local-protocol.json'),'METHOD.md':sha(root/'evaluation/experiment/METHOD.md')}

def validate_evidence(root):
    from evaluation.experiment.judge import evaluate_plan,Verdict,DIGEST
    from evaluation.experiment.rubric import object_json
    root=Path(root);current=root/'data/experiment/current'
    partitions.verify_snapshot(current)
    ds={s:json.loads((current/(s.lower()+'.cases.json')).read_text()) for s in ('P1','P2','P3')}
    partitions.validate(ds)
    groups=partitions.validate_clusters(ds,json.loads((current/'semantic-clusters.json').read_text()))
    arithmetic=json.loads((current/'arithmetic-reference-checks.json').read_text())
    expected={c['id']:c['expected_json'] for d in ds.values() for c in d['cases'] if c['task']=='reasoning'}
    checks=arithmetic['checks']
    if len(checks)!=40 or {c['case_id'] for c in checks}!=set(expected) or not all(c['passed'] and c['reference']==expected[c['case_id']] for c in checks):raise ValueError('Arithmetic evidence incomplete or stale.')
    if arithmetic['script_sha256']!=sha(current/'arithmetic-reference-check.py'):raise ValueError('Arithmetic source changed.')
    plan=json.loads((root/FILES['judge_plan']).read_text())
    if plan['thresholds']!={'valid_schema':18,'base_matches_at_least':10,'good_accepted_at_least':5,'bad_rejected_at_least':5,'style_stable_at_least':5} or plan['digest']!=DIGEST:
        raise ValueError('Judge control plan changed.')
    if plan['source_sha256']!=sha(root/'evaluation/experiment/judge.py'):raise ValueError('Judge source differs from control run.')
    journal=[json.loads(s) for s in (root/FILES['judge_journal']).read_text().splitlines()]
    rows=[];started=set();finished=set();planned={c['id']:c for c in plan['controls']}
    for event in journal:
        if event['event']=='started':
            if event['id'] in started:raise ValueError('Duplicate judge attempt.')
            started.add(event['id'])
        elif event['event']=='result':
            row=event['row'];id=row['id']
            if id not in started or id in finished or id not in planned:raise ValueError('Invalid judge journal.')
            if any(row[k]!=v for k,v in planned[id].items()):raise ValueError('Judge control labels or contents changed.')
            if row['outcome_unknown'] or Verdict.model_validate(object_json(row['raw']['response'])).model_dump()!=row['verdict']:raise ValueError('Uncertain or inconsistent judge evidence.')
            finished.add(id);rows.append(row)
        else:raise ValueError('Unknown judge event.')
    if started!=finished or finished!=set(planned):raise ValueError('Incomplete judge controls.')
    judge=evaluate_plan(rows)
    if not judge['passed'] or judge!=json.loads((root/FILES['judge_result']).read_text()):raise ValueError('Judge failed prespecified controls.')
    return {'materials':{'P1':100,'P2':25,'P3':75},'reasoning_references_checked':40,'provisional_groups':groups['cluster_count'],'judge_control':judge,'human_reviews':0,'semantic_independence_validated':False,'code_functional_evaluator_ready':False}

def create_record(path,root=ROOT):
    root=Path(root);protocol=cfg.load_protocol(root/'evaluation/experiment/local-protocol.json')
    if protocol.get('evaluation_method')!=METHOD_ID:raise ValueError('Current protocol does not adopt this method.')
    evidence=validate_evidence(root)
    record={'version':'objective-ai-method-record-v1','method_id':METHOD_ID,'created_at':datetime.now(timezone.utc).isoformat(),'material_sha256':bindings(protocol,root),'evidence_sha256':{k:sha(root/v) for k,v in FILES.items()},'summary':evidence,'human_reviews':0,'human_agreement_claimed':False,'academic_approval_claimed':False,'purpose':'Technical evidence permits data capture under the declared objective/AI design; not human approval.'}
    path=Path(path)
    with path.open('x') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.write('\n')
    return record

def verify_record(path,protocol,root=ROOT):
    if path is None:raise ValueError('Technical method evidence required for capture.')
    root=Path(root);record=json.loads(Path(path).read_text())
    if record.get('version')!='objective-ai-method-record-v1' or record.get('method_id')!=METHOD_ID or protocol.get('evaluation_method')!=METHOD_ID:raise ValueError('Unsupported evaluation method record.')
    if record.get('human_reviews')!=0 or record.get('human_agreement_claimed') is not False or record.get('academic_approval_claimed') is not False:raise ValueError('The record must not invent human review or academic approval.')
    if record['material_sha256']!=bindings(protocol,root):raise ValueError('Method record refers to different materials.')
    if record['evidence_sha256']!={k:sha(root/v) for k,v in FILES.items()}:raise ValueError('Method evidence changed.')
    if record['summary']!=validate_evidence(root):raise ValueError('Method summary differs from evidence.')
    return {'file_sha256':sha(path),'provenance':'objective_checks_and_disclosed_AI_review','human_scores_created':0,'method_id':METHOD_ID}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('new_record',type=Path);a=p.parse_args();r=create_record(a.new_record);print(json.dumps(r['summary'],ensure_ascii=False,indent=2))
