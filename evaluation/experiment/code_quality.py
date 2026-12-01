"""Four-axis code assessment from original isolated fixtures and disclosed AI inspection.

No model execution, new fixtures, response repair, human reviews or catalogue activation.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import subprocess

from evaluation.experiment import capture, code_checks, configuration as cfg, contract_audit, grade_open

ROOT=Path(__file__).resolve().parents[2]
AUDIT=ROOT/'data/experiment/p1_code_audit'
PROBE=ROOT/'data/experiment/p1_code_large_integer_probe'


def objective_format(packet):
    code,plain=code_checks.extract(packet['response'])
    tree=ast.parse(code)
    only_function=len(tree.body)==1 and isinstance(tree.body[0],ast.FunctionDef)
    no_extras=only_function and not any(isinstance(n,(ast.Import,ast.ImportFrom)) for n in ast.walk(tree))
    no_extras=no_extras and ast.get_docstring(tree.body[0]) is None
    checks=packet['case']['format_checks']
    first=plain and only_function and tree.body[0].name==packet['case']['code_tests']['function']
    second=no_extras and ('markdown' not in checks[1].lower() or plain)
    return [first,second]


def assess(packet,annotation,contract):
    if annotation['assignment_id']!=packet['assignment_id'] or annotation['response_sha256']!=packet['response_sha256']:
        raise ValueError('Annotation identity or original answer changed.')
    anchors=annotation['anchors'];cl=annotation['cl']
    if len(anchors)!=3 or any(type(a) is not bool for a in anchors) or len(annotation['anchor_evidence'])!=3:
        raise ValueError('Three inspected anchors and their evidence are required.')
    if type(cl) is not int or not 0<=cl<=3 or not annotation['clarity_evidence']:
        raise ValueError('Clarity inspection is required.')
    if any(not isinstance(s,str) or not s.strip() for s in annotation['anchor_evidence']):
        raise ValueError('Missing anchor evidence.')
    f=packet['fixture_result'];passed=f['fixtures_passed'];total=f['original_fixture_count']
    if not f['executed'] or not f['cleanup_confirmed'] or not 0<=passed<=total or total<1:
        raise ValueError('Original isolated fixture evidence is incomplete.')
    if contract['assessment']=='uncertain':
        return {'Q_IA':None,'verdict':None,'eligibility_issues':['functional_contract_uncertain']}
    if contract['assessment'] not in ('violated','no_additional_issue_identified'):
        raise ValueError('Unknown contract inspection.')
    c=0 if passed==0 else 1 if passed/total<.5 else 2 if passed<total or contract['assessment']=='violated' else 3
    flags=objective_format(packet)
    scores={'c':c,'cov':sum(anchors),'i':3 if all(flags) else 2 if any(flags) else 0,'cl':cl,
        'critical_error':contract['critical_error_assessment']}
    if type(scores['critical_error']) is not bool:raise ValueError('Critical-error state is uncertain.')
    return {'Q_IA':grade_open.q_value(scores),'verdict':scores,'eligibility_issues':[],
        'functional_evidence':{'original_fixtures_passed':passed,'original_fixture_count':total,
            'contract_assessment':contract['assessment'],'contract_evidence':contract['evidence']},
        'anchors':[{'correct':a,'reference':ref,'evidence':why} for a,ref,why in zip(anchors,packet['case']['expected_points'],annotation['anchor_evidence'])],
        'format_checks':[{'passed':flag,'requirement':check} for flag,check in zip(flags,packet['case']['format_checks'])],
        'clarity_evidence':annotation['clarity_evidence']}


def prepare(folder):
    packets=json.loads((AUDIT/'packets.json').read_text())
    source=ROOT/'data/experiment/p1_prepared'
    cases={c['id']:c for c in json.loads((source/'p1.cases.json').read_text())['cases']}
    original={e['assignment_id']:e for e in capture.read_lines(source/'capture-journal.jsonl') if e['event']=='result'}
    fixtures={e['result']['assignment_id']:e['result'] for e in capture.read_lines(ROOT/'data/experiment/p1_code_checks/journal.jsonl') if e['event']=='result'}
    contract_audit.verify_packets(packets,cases,original,fixtures)
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=False)
    capture.write_new(folder/'packets.json',packets)
    names=['data/experiment/p1_code_audit/annotations.json','data/experiment/p1_code_audit/packets.json',
        'data/experiment/p1_prepared/capture-journal.jsonl','data/experiment/p1_prepared/RUBRIC.md',
        'data/experiment/p1_code_checks/journal.jsonl','data/experiment/p1_code_large_integer_probe/plan.json',
        'data/experiment/p1_code_large_integer_probe/result.json','evaluation/experiment/code_quality.py',
        'evaluation/experiment/code_checks.py','evaluation/experiment/contract_probe.py']
    plan={'version':'p1-code-four-axis-v1','created_at':capture.now(),
        'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        'source_sha256':{n:cfg.sha(ROOT/n) for n in names},'packet_sha256':cfg.sha(folder/'packets.json'),
        'assessor':'Codex assistant in this conversation; exact model revision and sampling parameters not observable',
        'blindness_claimed':False,'previous_results_exposed':True,'human_reviews':0,'new_generator_calls':0,
        'method':'Original rubric v3: code correctness derived from isolated fixtures and disclosed contract inspection; three anchors and clarity inspected by the assistant; published format checks applied literally.',
        'post_hoc_probe':'One isolated exception probe resolves the old C13-B uncertainty; original fixtures and denominator unchanged.',
        'limitations':['AI inspection is not independent validation or proof of the complete domain.',
            'Published format checks overlap for cases C06-C20: Markdown fails both; this overlap is retained and disclosed, not reweighted.',
            'The assessor previously saw aggregate results and contract issues. No human calibration or reviewer agreement is claimed.']}
    capture.write_new(folder/'plan.json',plan);return plan


def export(folder):
    folder=Path(folder);plan=json.loads((folder/'plan.json').read_text())
    if cfg.sha(folder/'packets.json')!=plan['packet_sha256']:raise ValueError('Packet changed.')
    for n,h in plan['source_sha256'].items():
        if cfg.sha(ROOT/n)!=h:raise ValueError('Source changed: '+n)
    packets=json.loads((folder/'packets.json').read_text());annotations=json.loads((folder/'annotations.json').read_text())
    if len(packets)!=40 or len(annotations)!=40 or len({a['assignment_id'] for a in annotations})!=40:
        raise ValueError('Exactly forty distinct inspected annotations are required.')
    byid={a['assignment_id']:a for a in annotations};contracts={a['assignment_id']:a for a in json.loads((AUDIT/'annotations.json').read_text())}
    probe=json.loads((PROBE/'result.json').read_text());probe_plan=json.loads((PROBE/'plan.json').read_text())
    original=next(p for p in packets if p['assignment_id']=='P1-C13-B')
    if (probe['status']!='raised' or probe['exception']!='OverflowError' or not probe['cleanup_confirmed']
        or probe['plan_sha256']!=cfg.sha(PROBE/'plan.json') or probe_plan['response_sha256']!=original['response_sha256']):
        raise ValueError('Post-hoc probe does not resolve the declared uncertainty.')
    contracts['P1-C13-B']={**contracts['P1-C13-B'],'assessment':'violated','critical_error_assessment':True,
        'evidence':'Post-hoc isolated call with valid positive integer 10**400 raises OverflowError at n**0.5. Original six fixtures still pass and are not changed.'}
    rows=[]
    for packet in packets:
        key=packet['assignment_id'];a=assess(packet,byid[key],contracts[key]);case=packet['case']
        rows.append({'assignment_id':key,'response_sha256':packet['response_sha256'],'generator_slot':packet['fixture_result']['generator_slot'],
            'task':'code','semantic_group':case['semantic_group'],'previous_development_exposure':case['provenance']['previous_development_exposure'],
            'attempted':True,**a})
    result={'version':plan['version'],'created_at':capture.now(),'plan_sha256':cfg.sha(folder/'plan.json'),
        'annotations_sha256':cfg.sha(folder/'annotations.json'),'summary':grade_open.aggregate(rows),
        'models':{s:grade_open.aggregate([r for r in rows if r['generator_slot']==s]) for s in ('A','B')},
        'coverage_complete':all(r['Q_IA'] is not None for r in rows),'human_reviews':0,'new_model_api_calls':0,
        'new_generated_code_executions_in_this_step':0,'separate_post_hoc_probe_executions':1,
        'original_fixture_counts_per_generator':121,'catalogue_activated':False,
        'assessor':plan['assessor'],'limitations':plan['limitations']}
    capture.write_new(folder/'grades.json',rows);capture.write_new(folder/'result.json',result)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['prepare','report']);parser.add_argument('folder',type=Path)
    args=parser.parse_args();result=prepare(args.folder) if args.action=='prepare' else export(args.folder)
    print(json.dumps(result,ensure_ascii=False,indent=2))
