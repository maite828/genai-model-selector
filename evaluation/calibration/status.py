"""Read-only quality progress audit. No inference, code execution or human grading."""
import argparse
from collections import Counter
import csv
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from evaluation.calibration.objective_checks import check_json
from evaluation.calibration.code_checks import source


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def audit(folder):
    folder=Path(folder);manifest=json.loads((folder/'capture_manifest.json').read_text())
    for relative,digest in manifest['input_sha256'].items():
        if sha(folder/relative)!=digest:raise ValueError('Frozen calibration inputs were modified')
    cases={c['id']:c for c in json.loads((folder/'snapshot_material/cases.json').read_text())['cases']}
    plan=json.loads((folder/'RESTRINGIDO_execution_plan.json').read_text())
    records=[json.loads(line) for line in (folder/'RESTRINGIDO_responses.jsonl').read_text().splitlines() if line.strip()]
    allowed={p['response_id']:(p['case_id'],p['model_id']) for p in plan}
    if len(allowed)!=len(plan) or len({r['response_id'] for r in records})!=len(records):raise ValueError('Duplicate response identifier')
    for r in records:
        if allowed.get(r['response_id'])!=(r['case_id'],r['model_id']):raise ValueError('Response is not in the frozen execution plan')
    cells=[]
    for model in sorted({p['model_id'] for p in plan}):
        for task in sorted({c['task'] for c in cases.values()}):
            intended=[p for p in plan if p['model_id']==model and cases[p['case_id']]['task']==task]
            observed=[r for r in records if r['model_id']==model and cases[r['case_id']]['task']==task]
            checks=[check_json(r.get('response'),cases[r['case_id']]['expected_json']) for r in observed if 'expected_json' in cases[r['case_id']]]
            cells.append({'model_id':model,'task':task,'planned':len(intended),'captured':len(observed),
                'completed':sum(r['status']=='completed' for r in observed),
                'missing':len(intended)-len(observed),'json_reference_cases':len(checks),
                'valid_json_objects':sum(c['json_object_valid'] for c in checks),
                'reference_matches':sum(c['reference_match'] for c in checks),'human_quality':None})
    human=[];score_fields=['correccion_0_3','cobertura_0_3','instrucciones_0_3','claridad_0_3']
    for who in ['Maite','Arturo']:
        for location in [folder/('evaluacion_'+who)/'puntuaciones.csv',folder/manifest['latest_review_snapshot']/('evaluacion_'+who)/'puntuaciones.csv']:
            with location.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
            human.append({'reviewer':who,'packet':'original' if location.parent.parent==folder else 'latest_anonymous_snapshot',
                'rows':len(rows),'rows_with_any_scores':sum(any(r.get(k,'').strip() for k in score_fields) for r in rows),
                'rows_with_all_scores':sum(all(r.get(k,'').strip() for k in score_fields) for r in rows),
                'file_sha256':sha(location),'authentication_or_human_validation_inferred':False})
    by_id={r['response_id']:r for r in records};code=[]
    paths=sorted(folder.glob('RESTRINGIDO_code_checks_*.json'))
    if paths:
        original=json.loads(paths[-1].read_text())
        packet=folder/manifest['latest_review_snapshot']/'evaluacion_Maite/respuestas_anonimas.json'
        if sha(packet)!=original['review_packet_sha256']:raise ValueError('Code report and anonymous packet disagree')
        for row in original['results']:
            response=by_id[row['response_id']];case=cases[row['case_id']]
            if case['task']!='code' or response['case_id']!=row['case_id']:raise ValueError('Code assignment mismatch')
            program=source(response['response'],case['code_tests']['function'])
            if hashlib.sha256(program.encode()).hexdigest()!=row['source_sha256']:raise ValueError('Code source changed after sandbox check')
            if len(row['fixtures'])!=row['total'] or sum(x['passed'] for x in row['fixtures'])!=row['passed']:raise ValueError('Code result counts disagree')
            code.append({'model_id':response['model_id'],'task':'code','passed':row['passed'],'total':row['total'],
                         'all_fixture_values_passed':row['passed']==row['total'],'contract_ok':row['contract_ok']})
    return {'created_at':datetime.now(timezone.utc).isoformat(),'purpose':'progress and integrity audit, not human ratings or empirical model profiles',
        'input_hashes_verified':True,'responses_sha256':sha(folder/'RESTRINGIDO_responses.jsonl'),
        'source_sha256':sha(Path(__file__)),'cases_prepared':len(cases),'target_cases':100,
        'cases_still_to_prepare':100-len(cases),'planned_responses':len(plan),'captured_responses':len(records),
        'missing_responses':len(plan)-len(records),'capture_statuses':dict(Counter(r['status'] for r in records)),
        'cells':cells,'human_sheets':human,
        'code':{'historical_results_rechecked_without_execution':bool(paths),'responses':len(code),
                'fixtures_passed':sum(r['passed'] for r in code),'fixtures_total':sum(r['total'] for r in code),
                'all_values_passed':sum(r['all_fixture_values_passed'] for r in code),
                'all_values_and_contract_passed':sum(r['all_fixture_values_passed'] and r['contract_ok'] for r in code),
                'by_model':{m:{'passed':sum(r['passed'] for r in code if r['model_id']==m),
                               'total':sum(r['total'] for r in code if r['model_id']==m)} for m in sorted({r['model_id'] for r in code})}},
        'network_calls':0,'generated_code_executed_by_this_audit':False,
        'p2_or_p3_accessed_by_this_audit':False,'catalogue_updated':False,
        'limitations':['Five cases per family; not the full P1 target.',
                       'Objective JSON and code counts are not global Q.',
                       'Filled cells alone do not authenticate a human review; no agreement or consensus inferred.',
                       'AI-assisted proposals are not counted as human ratings.']}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('folder',type=Path);args=parser.parse_args()
    report=audit(args.folder)
    target=args.folder/('quality-progress-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');target.chmod(0o600)
    print(json.dumps({k:report[k] for k in ['captured_responses','missing_responses','code','human_sheets']},ensure_ascii=False));print(target)
