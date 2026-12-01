"""Export a complete, provenance-bound open-family P1 quality component.

No inference, active catalogue changes, numeric defaults for missing scores or
conversion of objective reasoning/code checks into four-axis Q_IA.
"""
import argparse
import json
import math
from pathlib import Path
import statistics

from catalogue import Catalogue, TASKS
from evaluation.experiment import capture, configuration as cfg, grade_open, mistral_quality


def build(summary, rows):
    if not summary['control_summary']['passed']:
        raise ValueError('Quality control gate failed.')
    if not summary['completed'] or summary['api_calls_P1'] != 60:
        raise ValueError('Uniform P1 assessment is incomplete.')
    if len(rows) != 120 or len({r['assignment_id'] for r in rows}) != 120:
        raise ValueError('Expected exactly 120 distinct original assignments.')
    if len({r['blind_id'] for r in rows}) != 120:
        raise ValueError('Duplicate blind identity.')
    families = grade_open.FAMILIES
    cells = {(s,t):[] for s in ('A','B') for t in families}
    for row in rows:
        key = (row['generator_slot'], row['task'])
        if key not in cells or not row['attempted']:
            raise ValueError('Unexpected or unattempted original assignment.')
        q = row['Q_IA']; scores = row['verdict']
        if q is not None:
            if type(q) not in (int,float) or not math.isfinite(q) or not 0 <= q <= 1:
                raise ValueError('Nonfinite or invalid quality.')
            if row['eligibility_issues'] or not scores:
                raise ValueError('An ineligible score cannot populate quality.')
            if any(type(scores.get(k)) is not int or not 0 <= scores[k] <= 3 for k in ('c','cov','i','cl')):
                raise ValueError('Invalid rubric dimensions.')
            if type(scores.get('critical_error')) is not bool:
                raise ValueError('Critical-error state is missing.')
            if abs(q-grade_open.q_value(scores)) > 1e-12:
                raise ValueError('Quality differs from the frozen weighted rubric.')
        cells[key].append(row)
    if any(len(group) != 20 for group in cells.values()):
        raise ValueError('Expected twenty assignments per model and open family.')
    models = []
    details = {}
    for slot, ident, name in [('A','local-small','Llama 3.2 3.2B Q4_K_M'),('B','local-large','Qwen 2.5 7.6B Q4_K_M')]:
        details[slot] = {}
        quality = dict.fromkeys(TASKS); samples = dict.fromkeys(TASKS,0)
        for task in families:
            group = cells[slot,task]
            part = grade_open.aggregate(group)
            values = [r['Q_IA'] for r in group if r['Q_IA'] is not None]
            part['sample_standard_deviation'] = statistics.stdev(values) if len(values)>1 else None
            part['complete_twenty_case_component'] = len(values)==20
            part['previous_exposure'] = {str(flag).lower():grade_open.aggregate([r for r in group if r['previous_development_exposure']==flag]) for flag in (True,False)}
            details[slot][task] = part
            # Partial means remain descriptive; a candidate metric uses all twenty cases.
            if len(values)==20: quality[task]=part['Q_IA_mean']
            samples[task]=len(values)
        models.append({'id':ident,'name':name,'location':'local','quality':quality,'quality_samples':samples,
            'eur_per_1k':None,'g_per_1k':None,'evidence':{
                'quality':{'kind':'estimated','reference':'evaluation/evidence/p1-open-quality.json'},
                'cost':{'kind':'unknown'},'emissions':{'kind':'unknown'}}})
    candidate = Catalogue.model_validate({'version':'p1-open-quality-component-v1','mode':'empirical',
        'active_criteria':['quality','cost'],'models':models}).model_dump(mode='json')
    return {'version':'p1-open-quality-component-v1','source_protocol':summary['version'],
        'summary':grade_open.aggregate(rows),'models':details,
        'open_family_coverage_complete':all(v['complete_twenty_case_component'] for d in details.values() for v in d.values()),
        'all_five_families_consolidated':False,'candidate':candidate,'catalogue_activated':False,
        'cost_profiles_complete':False,'human_reviews':0,'new_model_calls':0,'P2_P3_calls':0,
        'limitations':['Automatic estimates with small synthetic engineering controls; no independent human calibration.',
            'All original cases and missing scores are retained; partial cell means do not populate candidate quality.',
            'Reasoning and code still require complete four-axis assessment; fixture pass rates are separate objective metrics.',
            'Intervals describe declared groups and do not account for judge bias or unobserved dependence.',
            'This quality component does not activate a catalogue or release P2/P3.']}


def export(folder):
    folder=Path(folder)
    summary,rows=mistral_quality.report(folder)
    result=build(summary,rows)
    result['source_sha256']={name:cfg.sha(folder/name) for name in ('plan.json','control-journal.jsonl','p1-journal.jsonl','mapping.json')}
    result['exporter_sha256']=cfg.sha(__file__)
    capture.write_new(folder/'quality-component.json',result)
    capture.write_new(folder/'grades.json',rows)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('folder',type=Path)
    result=export(parser.parse_args().folder)
    print(json.dumps({k:result[k] for k in ('summary','open_family_coverage_complete','all_five_families_consolidated')},indent=2))
