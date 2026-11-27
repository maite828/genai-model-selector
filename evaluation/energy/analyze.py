"""Reanalyse an existing private capture without running sensors or models.
Never replaces the original controller report, including failed runs.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from energy import read_powermetrics,summarize_window


def analyze(folder):
    folder=Path(folder)
    original_path=folder/'experiment.json';raw=folder/'powermetrics.plist'
    original=json.loads(original_path.read_text())
    capture=read_powermetrics(raw)
    expected=original.get('expected_samples',120)
    if type(expected) is not int or expected not in (120,240):raise ValueError('Unsupported capture plan')
    if capture['samples']!=expected:raise ValueError('Incomplete capture for the declared plan')
    result={'status':'reanalysis_completed','created_at':datetime.now(timezone.utc).isoformat(),
        'original_controller_status':original.get('status'),'original_failure_type':original.get('failure_type'),
        'original_report_sha256':hashlib.sha256(original_path.read_bytes()).hexdigest(),
        'parser_sha256':hashlib.sha256((ROOT/'energy.py').read_bytes()).hexdigest(),
        'reanalysis_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'capture':{k:v for k,v in capture.items() if k!='intervals'},'phases':[],
        'purpose':original['purpose'],'quality_benchmark':False,'electricity_cost_eur':None}
    for phase in original['phases']:
        executions=phase.get('executions',[])
        summary={'kind':phase['kind'],'model':phase.get('model'),
            'executions':len(executions),'completed_executions':sum(e['http_status']==200 and e['execution']['status']=='completed' for e in executions),
            'exact_word_matches':sum(bool(e['advisory_exact_word_match']) for e in executions) if executions and all('advisory_exact_word_match' in e for e in executions) else None,
            'generation_latency_ms':[e['execution'].get('latency_ms') for e in executions],
            'energy_window':summarize_window(capture,phase['start_unix'],phase['end_unix']) if 'end_unix' in phase else None}
        if original.get('controller_version')=='sustained-energy-v2' and phase['kind']=='generation_block':
            from evaluation.energy.workload import assess_coverage
            summary['capture_assessment']=assess_coverage({**phase,'energy_window':summary['energy_window']},original.get('capture_plan'))
        result['phases'].append(summary)
    target=folder/('analysis-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');target.chmod(0o600)
    return target,result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('folder',type=Path)
    args=parser.parse_args();path,result=analyze(args.folder)
    print(json.dumps({'status':result['status'],'samples':result['capture']['samples'],
                      'duration_seconds':result['capture']['duration_seconds'],'phases':result['phases']},ensure_ascii=False))
    print(path)
