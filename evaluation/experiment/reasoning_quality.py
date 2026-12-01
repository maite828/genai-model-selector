"""Disclosed AI rubric inspection alongside unchanged typed JSON benchmarks."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from evaluation.experiment import capture, configuration as cfg, grade_open
from evaluation.experiment.rubric import object_json, json_coverage, delivery_type

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'data/experiment/p1_prepared'


def assess(packet,annotation):
    if annotation['assignment_id']!=packet['assignment_id'] or annotation['response_sha256']!=packet['response_sha256']:
        raise ValueError('Original identity changed.')
    if type(annotation['uncertain']) is not bool:raise ValueError('Explicit uncertainty required.')
    if annotation['uncertain']:
        if not annotation['reason'].strip():raise ValueError('Uncertainty evidence required.')
        return {'Q_IA':None,'verdict':None,'eligibility_issues':['reference_or_instruction_ambiguity'],'evidence':annotation['reason']}
    c=annotation['c'];cl=annotation['cl'];critical=annotation['critical_error']
    if any(type(n) is not int or not 0<=n<=3 for n in (c,cl)) or type(critical) is not bool:
        raise ValueError('Invalid rubric dimensions.')
    if not annotation['reason'].strip() or (c<3 and not annotation['quote'].strip()):raise ValueError('Reduced correctness needs evidence.')
    if annotation['quote'] and annotation['quote'] not in packet['response']:raise ValueError('Evidence is not an original quote.')
    if cl<3 and not annotation['clarity_reason'].strip():raise ValueError('Reduced clarity needs evidence.')
    reference=packet['case']['expected_json'];actual=object_json(packet['response'])
    coverage=json_coverage(packet['response'],reference)
    keys_types=actual is not None and set(actual)==set(reference) and all(delivery_type(actual[k],v) for k,v in reference.items())
    scores={'c':c,'cov':coverage['coverage_level'],'i':3 if keys_types else 2 if actual is not None else 0,'cl':cl,'critical_error':critical}
    return {'Q_IA':grade_open.q_value(scores),'verdict':scores,'eligibility_issues':[],
        'correctness_evidence':annotation['reason'],'original_quote':annotation['quote'],
        'clarity_evidence':annotation['clarity_reason'],'objective_coverage':coverage,
        'objective_format_checks':[actual is not None,keys_types]}


def prepare(folder):
    cases={c['id']:c for c in json.loads((SOURCE/'p1.cases.json').read_text())['cases']}
    events=capture.read_lines(SOURCE/'capture-journal.jsonl');packets=[]
    for event in events:
        if event['event']!='result' or cases[event['case_id']]['task']!='reasoning':continue
        value=event['result'];response=value['response']
        if value['status']!='completed' or not response:raise ValueError('Original response unavailable.')
        packets.append({'assignment_id':event['assignment_id'],'generator_slot':event['assignment_id'].rsplit('-',1)[1],
            'case':cases[event['case_id']],'response':response,'response_sha256':hashlib.sha256(response.encode()).hexdigest()})
    if len(packets)!=40 or len({p['assignment_id'] for p in packets})!=40:raise ValueError('Expected forty original reasoning answers.')
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=False);capture.write_new(folder/'packets.json',packets)
    plan={'version':'p1-reasoning-four-axis-v1','created_at':capture.now(),
        'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        'source_sha256':{str(p.relative_to(ROOT)):cfg.sha(p) for p in [SOURCE/'p1.cases.json',SOURCE/'capture-journal.jsonl',SOURCE/'RUBRIC.md',Path(__file__),Path(grade_open.__file__)]},
        'packet_sha256':cfg.sha(folder/'packets.json'),'human_reviews':0,'new_model_api_calls':0,
        'assessor':'Codex assistant in this conversation; exact model revision and sampling parameters not observable',
        'blindness_claimed':False,'previous_results_exposed':True,
        'method':'Original rubric v3: correction and clarity inspected by the assistant; structural JSON coverage and the two published format checks computed deterministically. Typed exact-match benchmark is retained separately.',
        'limitations':['Post-capture AI inspection is neither independent nor calibrated against humans.',
            'Primary conclusion/constraint contradictions receive C=0; relevant errors in a part of an otherwise partly correct answer may receive C=1, with explicit per-answer evidence.',
            'Unresolved day/hour representation instructions in R17 retain unknown Q and dimensions rather than choosing a favourable interpretation.',
            'Coverage is structural delivery and is not factual correctness. No original benchmark values or answers are changed.']}
    capture.write_new(folder/'plan.json',plan);return plan


def export(folder):
    folder=Path(folder);plan=json.loads((folder/'plan.json').read_text())
    if cfg.sha(folder/'packets.json')!=plan['packet_sha256']:raise ValueError('Packets changed.')
    for n,h in plan['source_sha256'].items():
        if cfg.sha(ROOT/n)!=h:raise ValueError('Frozen source changed.')
    packets=json.loads((folder/'packets.json').read_text());annotations=json.loads((folder/'annotations.json').read_text())
    if len(annotations)!=40 or len({a['assignment_id'] for a in annotations})!=40:raise ValueError('Expected forty distinct inspections.')
    byid={a['assignment_id']:a for a in annotations};rows=[]
    for packet in packets:
        case=packet['case'];key=packet['assignment_id']
        rows.append({'assignment_id':key,'response_sha256':packet['response_sha256'],'generator_slot':packet['generator_slot'],
            'task':'reasoning','semantic_group':case['semantic_group'],'previous_development_exposure':case['provenance']['previous_development_exposure'],
            'attempted':True,**assess(packet,byid[key])})
    result={'version':plan['version'],'created_at':capture.now(),'plan_sha256':cfg.sha(folder/'plan.json'),
        'annotations_sha256':cfg.sha(folder/'annotations.json'),'summary':grade_open.aggregate(rows),
        'models':{s:grade_open.aggregate([r for r in rows if r['generator_slot']==s]) for s in ('A','B')},
        'all_original_answers_accounted':len(rows)==40,'coverage_complete':all(r['Q_IA'] is not None for r in rows),
        'human_reviews':0,'new_model_api_calls':0,'P2_P3_calls':0,'catalogue_activated':False,
        'original_typed_match_counts_changed':False,'assessor':plan['assessor'],'limitations':plan['limitations']}
    capture.write_new(folder/'grades.json',rows);capture.write_new(folder/'result.json',result)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['prepare','report']);parser.add_argument('folder',type=Path)
    args=parser.parse_args();print(json.dumps(prepare(args.folder) if args.action=='prepare' else export(args.folder),ensure_ascii=False,indent=2))
