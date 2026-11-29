"""Validate and export draft P1 material. No model calls or generated-code execution."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FAMILIES = {'knowledge':'K','reasoning':'R','code':'C','summary':'S','writing':'W'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate(data, excluded_prompts=()):
    if data.get('split') != 'P1_characterization_draft' or data.get('protocol_status') != 'draft_not_frozen':
        raise ValueError('Only draft P1 is supported; no P2/P3 or execution.')
    cases = data['cases']
    if Counter(c['task'] for c in cases) != {f:20 for f in FAMILIES}:
        raise ValueError('P1 requires twenty cases per family.')
    for field in ('id','prompt','semantic_group'):
        if len({c[field].strip() for c in cases}) != 100:
            raise ValueError('Duplicate or missing '+field)
    excluded = {p.strip() for p in excluded_prompts}
    for c in cases:
        if c['id'] not in {f'P1-{FAMILIES[c["task"]]}{i:02}' for i in range(1,21)}:
            raise ValueError('Unexpected identifier.')
        if c['prompt'].strip() in excluded or not c['prompt'].strip():
            raise ValueError('Development reuse outside declared seed or empty prompt.')
        if c['privacy'] != 'public' or not c['public_synthetic'] or c['allow_remote']:
            raise ValueError('This draft is public synthetic, local-only.')
        if 'difficulty' in c or len(c['expected_points']) != 3:
            raise ValueError('Invalid rubric or unvalidated difficulty.')
        for field in ('expected_points','critical_errors','format_checks'):
            if not c[field] or not all(isinstance(v,str) and v.strip() for v in c[field]):
                raise ValueError('Missing rubric fields.')
        if c['task']=='code':
            spec=c['code_tests']
            if not spec['preserve_inputs'] or len(spec['fixtures'])<6:
                raise ValueError('Code contract incomplete.')
            for fixture in spec['fixtures']:
                if not isinstance(fixture['args'],list) or 'expected' not in fixture:
                    raise ValueError('Code fixture incomplete.')
        json.dumps(c,allow_nan=False)
    return cases


def excluded_prompts():
    paths=[ROOT/'evaluation/pilot/cases.json', ROOT/'evaluation/improvement/five_family_cases.json']
    return [c['prompt'] for p in paths for c in json.loads(p.read_text())['cases']]


def prepare(destination):
    data=json.loads((HERE/'p1.cases.json').read_text())
    cases=validate(data,excluded_prompts())
    if sha(ROOT/'evaluation/calibration/cases.json') != data['source_seed_sha256']:
        raise ValueError('Historical seed has changed.')
    destination=Path(destination)
    # No overwrite of any earlier materials or reviews.
    destination.mkdir(parents=True,exist_ok=False)
    for name in ('p1.cases.json','RUBRIC.md','README.md'):
        (destination/name).write_bytes((HERE/name).read_bytes())
    requests=[]
    for c in cases:
        requests.append(dict(case_id=c['id'],prompt=c['prompt'],task=c['task'],privacy='public',allow_remote=False,
                             expected_format='json' if 'expected_json' in c else 'text',output_tokens=512))
    (destination/'requests.P1.only.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in requests))
    with (destination/'revision_materiales.csv').open('w',encoding='utf-8-sig',newline='') as f:
        fields=['case_id','family','semantic_group','previous_development_exposure','referencia_revisada_por','grupo_semantico_revisado_por','observaciones','estado']
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for c in cases:
            w.writerow(dict(case_id=c['id'],family=c['task'],semantic_group=c['semantic_group'],previous_development_exposure=c['provenance']['previous_development_exposure'],estado='pending_actual_review'))
    # Placeholders represent two as-yet-unfrozen generator slots, not response IDs or blind packets.
    for author in ('Maite','Arturo'):
        with (destination/f'revision_{author}_VACIA.csv').open('w',encoding='utf-8-sig',newline='') as f:
            fields=['case_id','generator_slot','estado','correccion_0_3','cobertura_0_3','instrucciones_0_3','claridad_0_3','error_critico','evidencia']
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
            for c in cases:
                for slot in ('A_NOT_FROZEN','B_NOT_FROZEN'):
                    w.writerow(dict(case_id=c['id'],generator_slot=slot,estado='not_executed'))
    manifest=dict(version='p1-material-package-v1',status='draft_not_frozen',cases=len(cases),family_counts=dict(Counter(c['task'] for c in cases)),
                  planned_generator_slots=2,planned_responses=200,captured_responses=0,human_ratings_completed=0,
                  independent_blind_review_packets_created=False,P2_P3_prepared=False,final_test_opened=False,
                  semantic_independence_validated=False,source_sha256={n:sha(HERE/n) for n in ('p1.cases.json','RUBRIC.md','README.md','materials.py')},
                  artifact_sha256={p.name:sha(p) for p in sorted(destination.iterdir()) if p.is_file()})
    (destination/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    return manifest


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare',type=Path,help='New directory; never overwrite.')
    args=parser.parse_args()
    if args.prepare:
        print(json.dumps(prepare(args.prepare),ensure_ascii=False,indent=2))
    else:
        data=json.loads((HERE/'p1.cases.json').read_text())
        cases=validate(data,excluded_prompts())
        print(json.dumps({'cases':len(cases),'families':dict(Counter(c['task'] for c in cases)),
                          'status':'draft_not_frozen','model_calls':0}))
