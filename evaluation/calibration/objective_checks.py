"""Audit predeclared JSON references only; never assign human Q or execute code."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import unicodedata


def normalized(text):
    return ''.join(c for c in unicodedata.normalize('NFD',text.strip().casefold()) if not unicodedata.combining(c))


def equivalent(actual,expected):
    if type(actual) is bool or type(expected) is bool:return type(actual) is type(expected) and actual==expected
    if isinstance(actual,(int,float)) and isinstance(expected,(int,float)):
        return math.isfinite(actual) and math.isclose(actual,expected,rel_tol=0,abs_tol=1e-9)
    if isinstance(actual,str) and isinstance(expected,str):return normalized(actual)==normalized(expected)
    if isinstance(actual,dict) and isinstance(expected,dict):
        return actual.keys()==expected.keys() and all(equivalent(actual[k],expected[k]) for k in expected)
    if isinstance(actual,list) and isinstance(expected,list):
        return len(actual)==len(expected) and all(equivalent(a,b) for a,b in zip(actual,expected))
    return type(actual) is type(expected) and actual==expected


def check_json(text,expected):
    def pairs(items):
        result={}
        for key,value in items:
            if key in result:raise ValueError('duplicate')
            result[key]=value
        return result
    def bad_constant(_):raise ValueError('nonfinite')
    def finite(value):
        if isinstance(value,float) and not math.isfinite(value):raise ValueError('nonfinite')
        if isinstance(value,dict):
            for child in value.values():finite(child)
        if isinstance(value,list):
            for child in value:finite(child)
    try:
        actual=json.loads(text,object_pairs_hook=pairs,parse_constant=bad_constant)
        finite(actual)
        if not isinstance(actual,dict):raise ValueError('object required')
    except (ValueError,TypeError,RecursionError):return {'json_object_valid':False,'reference_match':False}
    return {'json_object_valid':True,'reference_match':equivalent(actual,expected)}


def audit(out):
    cases={c['id']:c for c in json.loads((out/'snapshot_material/cases.json').read_text())['cases']}
    path=out/'RESTRINGIDO_responses.jsonl'
    records=[json.loads(s) for s in path.read_text().splitlines()]
    checks=[]
    for record in records:
        case=cases[record['case_id']]
        row={'response_id':record['response_id'],'case_id':case['id'],'model_id':record['model_id'],
             'capture_status':record['status'],'human_Q':None}
        if 'expected_json' in case:
            row.update(check_type='predeclared_json',**check_json(record.get('response'),case['expected_json']))
        elif case['task']=='code':row.update(check_type='functional_checks_pending',code_executed=False)
        else:row['check_type']='human_review_pending'
        checks.append(row)
    report={'created_at':datetime.now(timezone.utc).isoformat(),'scope':'Auxiliary reference audit; not human grading or consensus.',
            'case_sha256':hashlib.sha256((out/'snapshot_material/cases.json').read_bytes()).hexdigest(),
            'responses_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'auditor_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'limitations':['String synonyms require human review even if literal reference matching fails.',
                           'JSON validity alone does not prove natural generation termination.',
                           'No generated code was executed and no human scores were filled.'], 'checks':checks}
    target=out/('RESTRINGIDO_objective_checks_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'.json')
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    return target


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Auditar referencias JSON sin ejecutar modelos ni codigo generado')
    parser.add_argument('prepared',type=Path)
    print(audit(parser.parse_args().prepared))
