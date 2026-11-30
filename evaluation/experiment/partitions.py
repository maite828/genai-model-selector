"""Audit draft partitions and record a hash commitment. Never execute or release P3."""
import argparse
from collections import Counter
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
FAMILIES={'knowledge':'K','reasoning':'R','code':'C','summary':'S','writing':'W'}
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def normalized(text):return ' '.join(re.findall(r'\w+',text.casefold()))

def validate(datasets, exclusions=()):
    if set(datasets)!={'P1','P2','P3'}:raise ValueError('Exactly P1, P2 and P3 required.')
    seen={field:{} for field in ('id','prompt','semantic_group')}
    excluded={normalized(p) for p in exclusions}
    for split,expected in [('P1',20),('P2',5),('P3',15)]:
        cases=datasets[split]['cases']
        if Counter(c['task'] for c in cases)!={f:expected for f in FAMILIES}:raise ValueError('Unbalanced '+split)
        for c in cases:
            if c['id'] not in {f'{split}-{FAMILIES[c["task"]]}{i:02}' for i in range(1,expected+1)}:raise ValueError('Unexpected ID.')
            if c.get('allow_remote') is not False or c.get('privacy')!='public' or c.get('public_synthetic') is not True:raise ValueError('Only public synthetic local cases.')
            if normalized(c['prompt']) in excluded:raise ValueError('Exact normalized development reuse.')
            for field in seen:
                value=normalized(c[field])
                if not value or value in seen[field]:raise ValueError('Duplicate '+field)
                seen[field][value]=split
            for field in ('expected_points','critical_errors','format_checks'):
                if not c.get(field) or not all(isinstance(v,str) and v.strip() for v in c[field]):raise ValueError('Missing anchors.')
            if len(c['expected_points'])!=3 or 'difficulty' in c:raise ValueError('Invalid rubric.')
            if c['task']=='code':
                spec=c['code_tests']
                if not spec['preserve_inputs'] or len(spec['fixtures'])<6:raise ValueError('Incomplete code contract.')
            json.dumps(c,allow_nan=False)
    return {'P1':100,'P2':25,'P3':75}

def validate_clusters(datasets, registry):
    expected={c['id']:split for split,d in datasets.items() for c in d['cases']}
    rows=registry['cases']
    if len(rows)!=len(expected) or {r['case_id'] for r in rows}!=set(expected):
        raise ValueError('Cluster registry must cover every case exactly once.')
    seen_ids=set();locations={}
    for row in rows:
        if row['case_id'] in seen_ids or row['partition']!=expected[row['case_id']]:raise ValueError('Invalid cluster case binding.')
        seen_ids.add(row['case_id'])
        cluster=row['cluster_id']
        if not isinstance(cluster,str) or not cluster.strip():raise ValueError('Missing cluster identifier.')
        if cluster in locations and locations[cluster]!=row['partition']:raise ValueError('Semantic cluster crosses partitions.')
        locations[cluster]=row['partition']
    return {'case_count':len(rows),'cluster_count':len(locations),'cross_partition_declared_cluster_conflicts':0,
            'semantic_independence_validated':False}

def p3_operational_ids(p3):
    # Fixed ordering by ID, first two per family. Never read responses, scores or timing.
    return [c['id'] for f in FAMILIES for c in sorted(p3['cases'],key=lambda c:c['id']) if c['task']==f and int(c['id'][-2:])<=2]

def prompt_rows(data):
    if data.get('split')!='P2':raise ValueError('Only P2 can be exported here. P3 release is not implemented.')
    return [{'case_id':c['id'],'prompt':c['prompt'],'task':c['task'],'privacy':'public','allow_remote':False,
             'expected_format':'json' if 'expected_json' in c else 'text','output_tokens':512} for c in data['cases']]

def verify_snapshot(directory):
    directory=Path(directory)
    record=json.loads((directory/"commitment.json").read_text())
    for name,digest in record["file_sha256"].items():
        if Path(name).name!=name or sha(directory/name)!=digest:
            raise ValueError("Snapshot integrity failed: "+name)
    return True

def snapshot(source, destination):
    source=Path(source);destination=Path(destination)
    p1=HERE/'p1.cases.json';paths={'P1':p1,'P2':source/'p2.cases.json','P3':source/'p3.cases.json'}
    ds={k:json.loads(p.read_text()) for k,p in paths.items()}
    excluded=[]
    for name in ('pilot-exclusions.json','development-exclusions.json'):
        excluded.extend(c['prompt'] for c in json.loads((HERE/'sources'/name).read_text())['cases'])
    counts=validate(ds,excluded)
    registry=json.loads((source/'semantic-clusters.json').read_text())
    clusters=validate_clusters(ds,registry)
    if destination.exists():raise FileExistsError('Never overwrite an existing commitment.')
    destination.mkdir(parents=True)
    for split,p in paths.items():(destination/(split.lower()+'.cases.json')).write_bytes(p.read_bytes())
    for path in (source/'semantic-clusters.json',HERE/'RUBRIC.md'):
        (destination/path.name).write_bytes(path.read_bytes())
    ids=p3_operational_ids(ds['P3'])
    plan={'version':'operational-subsample-v1','selection_rule':'First two IDs per family in the fixed P3 draft, before any model output. Not random sampling.','case_ids':ids,'strategies':['WSM','B1','B2'],'planned_inferences':30,'executed':False}
    (destination/'p3-op.plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n')
    (destination/'requests.P2.only.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in prompt_rows(ds['P2'])))
    public={'version':'partitions-commitment-v2','created_at':datetime.now(timezone.utc).isoformat(),'counts':counts,
            'families_per_split':{'P1':20,'P2':5,'P3':15},'exact_normalized_prompt_or_group_duplicates':0,
            'file_sha256':{p.name:sha(p) for p in sorted(destination.iterdir()) if p.is_file()},
            'P3_op_count':10,'P3_op_inferences':30,'P3_op_selection':'first two IDs per family; deterministic, before outputs, not random',
            'material_snapshot_committed':True,'formal_experiment_ready':False,'semantic_independence_validated':False,
            'cluster_check':clusters,'human_review_completed':False,'model_configuration_frozen':False,'P3_released_to_runner':False,
            'model_calls':0,'claims':'Hashes detect later changes; not encryption, access control, proof of human review or final protocol approval.'}
    (destination/'commitment.json').write_text(json.dumps(public,ensure_ascii=False,indent=2)+'\n')
    verify_snapshot(destination)
    return public

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path);parser.add_argument('new_snapshot',type=Path)
    args=parser.parse_args();print(json.dumps(snapshot(args.source,args.new_snapshot),ensure_ascii=False,indent=2))
