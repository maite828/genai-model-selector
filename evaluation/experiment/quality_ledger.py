"""Join all five P1 families without pooling competing assessment passes.

Every original answer gets exactly one record and a declared family-specific
assessor. Missing quality stays null; no global quality ranking is inferred.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path

from catalogue import Catalogue, TASKS
from evaluation.experiment import capture, configuration as cfg, grade_open

ROOT=Path(__file__).resolve().parents[2]


def build(cases, originals, components):
    expected={key for key,event in originals.items() if event['event']=='result'}
    rows=[row for component in components for row in component]
    if len(expected)!=200 or len(rows)!=200 or len({r['assignment_id'] for r in rows})!=200 or {r['assignment_id'] for r in rows}!=expected:
        raise ValueError('Exactly one assessment record is required for every original P1 assignment.')
    for row in rows:
        event=originals[row['assignment_id']];case=cases[event['case_id']]
        digest=hashlib.sha256(event['result']['response'].encode()).hexdigest()
        if (row['response_sha256']!=digest or row['task']!=case['task']
            or row['generator_slot']!=row['assignment_id'].rsplit('-',1)[1]
            or row['semantic_group']!=case['semantic_group'] or row['previous_development_exposure']!=case['provenance']['previous_development_exposure'] or not row['attempted']):
            raise ValueError('Assessment differs from its original answer or identity.')
        q=row['Q_IA'];scores=row['verdict']
        if q is not None:
            if type(q) not in (int,float) or not math.isfinite(q) or not 0<=q<=1:raise ValueError('Invalid quality.')
            if not scores or any(type(scores.get(k)) is not int or not 0<=scores[k]<=3 for k in ('c','cov','i','cl')) or type(scores.get('critical_error')) is not bool:raise ValueError('Invalid rubric dimensions.')
            if row['eligibility_issues'] or not scores or abs(q-grade_open.q_value(scores))>1e-12:
                raise ValueError('Ineligible or inconsistent quality.')
        elif not row['eligibility_issues']:
            raise ValueError('Missing quality needs an explicit reason.')
    cells={slot:{task:grade_open.aggregate([r for r in rows if r['generator_slot']==slot and r['task']==task]) for task in TASKS} for slot in ('A','B')}
    if any(v['planned']!=20 for family in cells.values() for v in family.values()):raise ValueError('Expected twenty original assignments per cell.')
    models=[]
    for slot,ident,name in [('A','local-small','Llama 3.2 3.2B Q4_K_M'),('B','local-large','Qwen 2.5 7.6B Q4_K_M')]:
        models.append({'id':ident,'name':name,'location':'local',
            'quality':{task:cells[slot][task]['Q_IA_mean'] if cells[slot][task]['rated']==20 else None for task in TASKS},
            'quality_samples':{task:cells[slot][task]['rated'] for task in TASKS},'eur_per_1k':None,'g_per_1k':None,
            'evidence':{'quality':{'kind':'estimated','reference':'evaluation/evidence/p1-quality-ledger.json'},
                'cost':{'kind':'unknown'},'emissions':{'kind':'unknown'}}})
    rated=sum(r['Q_IA'] is not None for r in rows)
    return {'version':'p1-quality-ledger-v1','planned':200,'accounted':len(rows),'rated':rated,'unrated':200-rated,
        'assessment_pass_complete':True,'all_cells_twenty_rated':rated==200,'models':cells,
        'primary_assessor_by_family':{'code':'Codex-assisted inspection plus original isolated fixtures and separate post-hoc exception probe',
            'reasoning':'Codex-assisted inspection plus deterministic structural checks',
            'knowledge':'Mistral v3 with objective format amendment','summary':'Mistral v3 with objective format amendment','writing':'Mistral v3 with objective format amendment'},
        'candidate':Catalogue.model_validate({'version':'p1-five-family-quality-candidate-v1','mode':'empirical','active_criteria':['quality','cost'],'models':models}).model_dump(mode='json'),
        'catalogue_activated':False,'cost_profiles_complete':False,'human_reviews':0,'P2_P3_calls':0,
        'limitations':['Different families have different disclosed assessment procedures; no cross-judge pooling within a family.',
            'All 200 original answers are accounted, but missing scores are not observations of zero quality.',
            'Candidate quality requires all twenty scores in a cell; partial means remain descriptive and do not activate that cell.',
            'There is no independently calibrated quality estimate or overall model ranking.',
            'Cost, environmental comparability, held-out privacy and final experimental gates remain separate.']}


def export(folder,open_folder):
    folder=Path(folder).resolve();open_folder=Path(open_folder).resolve()
    if not open_folder.is_relative_to(ROOT):raise ValueError('Open-family component must remain inside the project evidence workspace.')
    source=ROOT/'data/experiment/p1_prepared'
    cases={c['id']:c for c in json.loads((source/'p1.cases.json').read_text())['cases']}
    originals={e['assignment_id']:e for e in capture.read_lines(source/'capture-journal.jsonl') if e['event']=='result'}
    paths=[Path(open_folder)/'grades.json',ROOT/'data/experiment/p1_code_quality/grades.json',ROOT/'data/experiment/p1_reasoning_quality/grades.json']
    components=[json.loads(path.read_text()) for path in paths]
    from evaluation.experiment import mistral_quality
    remote_report,remote_rows=mistral_quality.report(open_folder)
    if not remote_report['control_summary']['passed'] or not remote_report['completed'] or remote_rows!=components[0]:raise ValueError('Open-family component differs from the completed frozen assessment.')
    result=build(cases,originals,components)
    result['source_sha256']={str(path.relative_to(ROOT)):cfg.sha(path) for path in [source/'capture-journal.jsonl',*paths,Path(__file__)]}
    folder.mkdir(parents=True,exist_ok=False)
    capture.write_new(folder/'result.json',result)
    capture.write_new(folder/'grades.json',[r for component in components for r in component])
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('folder',type=Path);parser.add_argument('--open-folder',type=Path,required=True)
    args=parser.parse_args();result=export(args.folder,args.open_folder)
    print(json.dumps({k:result[k] for k in ('planned','accounted','rated','unrated','assessment_pass_complete','all_cells_twenty_rated')},indent=2))
