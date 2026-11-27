"""Three-level development privacy audit. No real external requests or raw traces."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from privacy import inspect_privacy, VERSION, POLICY_SHA256
from router import RouteRequest, WEIGHTS, route


def evaluate(data):
    counts={'tp':0,'fp':0,'tn':0,'fn':0};failures=[];policy_total=0;policy_correct=0
    for case in data['cases']:
        detected=inspect_privacy(case['prompt'],'public',True)['sensitive_signal']
        truth=case['sensitive'];counts['tp' if truth and detected else 'fn' if truth else 'fp' if detected else 'tn']+=1
        if truth!=detected:failures.append({'id':case['id'],'kind':'false_negative' if truth else 'false_positive'})
        for label in ['public','internal','sensitive']:
            for opt_in in [False,True]:
                for profile in WEIGHTS:
                    request=RouteRequest(prompt=case['prompt'],privacy=label,allow_remote=opt_in,profile=profile)
                    result=route(request)
                    remote=next(c for c in result['candidates'] if c['location']=='remote')
                    policy_total+=1
                    # This tests application of the actual detector, not ground truth.
                    must_block=label!='public' or not opt_in or detected
                    policy_correct+=bool(not remote['eligible'])==must_block
    def fraction(n,d):return n/d if d else None
    return {'created_at':datetime.now(timezone.utc).isoformat(),'dataset_version':data['version'],
        'dataset_sha256':hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),
        'purpose':data['purpose'],'human_reviewed':data['human_reviewed'],
        'policy_version':VERSION,'policy_sha256':POLICY_SHA256,'detector':{**counts,
            'precision':fraction(counts['tp'],counts['tp']+counts['fp']),
            'recall':fraction(counts['tp'],counts['tp']+counts['fn']),
            'sensitivity_cases':counts['tp']+counts['fn'],'total':len(data['cases'])},
        'detector_misclassifications':failures,
        'policy':{'correct':policy_correct,'total':policy_total,'uses_detector_output_not_truth':True},
        'transport':{'real_external_calls_executed':0,'unauthorized_send_rate':None,
                     'reason':'No real transport experiment; do not infer zero leakage from routing.'},
        'limitations':['Development set authored after rules; not held-out accuracy.',
                       'Ground-truth labels require human review.',
                       'A false negative can permit a public-labelled remote route despite correct filter logic.',
                       'No OS-level network audit or legal privacy guarantee.']}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    data=json.loads(Path(__file__).with_name('cases.json').read_text())
    report=evaluate(data);args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ['detector','policy','transport']},ensure_ascii=False))
