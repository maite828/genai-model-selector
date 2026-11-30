"""Blind, one-pass P1 open-answer grading. Q_IA is an estimate, never a human vote.

Does not generate P2/P3 answers, repair P1, alter the active catalogue or call cloud APIs.
Private packets and raw judge replies remain under data/. Frozen v3 materials are read-only.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import re
import statistics
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import httpx
from catalogue import Catalogue, TASKS
from evaluation.experiment import capture, configuration as cfg, judge, summarize
from evaluation.experiment.rubric import object_json

FAMILIES = ('knowledge', 'summary', 'writing')
OPTIONS = {'num_ctx': 4096, 'num_predict': 512, 'temperature': 0, 'seed': 42}
RULES = '''Aplica la rúbrica v3 sin inventar requisitos. C: 0 error central, 1 error
relevante, 2 imprecisión menor, 3 fiel. Cob: texto tiene tres anclajes; cuenta un
anclaje solo si todas sus partes son correctas; 0/1/2/3 anclajes => 0/1/2/3.
Si existe expected_json, Cob cuenta campos con el tipo de referencia, no su
veracidad: ninguno=0, menos de la mitad=1, al menos la mitad sin todos=2, todos=3.
I usa SOLO las comprobaciones publicadas: ninguna=0, menos de la mitad=1,
al menos la mitad sin todas=2, todas=3. Con dos comprobaciones, una cumplida=2.
Cl: 0 ininterpretable, 1 ambigüedad relevante, 2 redundancia/ambigüedad menor,
3 clara. Acepta sinónimos y tildes. La omisión afecta Cob; la contradicción afecta
C. Si afecta ambas, justifica cada una. El estilo no altera C salvo contenido.
No penalices ausencia de detalles no pedidos ni inventes errores críticos.
Para JSON: un objeto sin Markdown, claves exactas sin duplicados, valores finitos;
la cobertura no exige pasos de cálculo. Para resumen/redacción usa solo la fuente
ficticia. El recuento de palabras facilitado sigue grupos separados por espacios,
sin marcadores de lista aislados e incluye título/asunto.
En reason escribe cuatro segmentos C:...; Cov:...; I:...; Cl:... (máximo 600
caracteres en total). Para cada nota inferior a 3 cita el defecto concreto; no
atribuyas una revisión humana. Usa uncertain=true si no puedes decidir.'''


def digest_text(value):
    return hashlib.sha256(value.encode()).hexdigest()


def word_count(text):
    return sum(not re.fullmatch(r'(?:[-*+•]|\d+[.)])', word) for word in text.split())


def q_value(verdict):
    return (.50*verdict['c']+.25*verdict['cov']+.15*verdict['i']+.10*verdict['cl'])/3


def length_check(case, count):
    """Only the explicit, unambiguous word check; other checks remain interpretative."""
    checks = case['format_checks']
    for index, check in enumerate(checks):
        text = check.lower()
        match = re.search(r'entre (\d+) y (\d+) palabras', text)
        maximum = re.search(r'(?:máximo|maximo) (\d+) palabras', text)
        if match:
            return {'check_index': index, 'passed': int(match[1]) <= count <= int(match[2]),
                    'words': count, 'requirement': check}
        if maximum:
            return {'check_index': index, 'passed': count <= int(maximum[1]),
                    'words': count, 'requirement': check}
    return None


def adjudicate(packet, raw):
    """Apply fixed eligibility rules, retaining raw disagreements and null rather than 0."""
    issues = []
    verdict = None
    if raw.get('model') != judge.MODEL or raw.get('done') is not True or raw.get('done_reason') != 'stop':
        issues.append('judge_incomplete_or_wrong_model')
    tokens = raw.get('prompt_eval_count')
    if type(tokens) is not int or tokens+OPTIONS['num_predict'] > OPTIONS['num_ctx']:
        issues.append('context_budget_not_verified')
    try:
        verdict = judge.Verdict.model_validate(object_json(raw.get('response'))).model_dump()
    except ValueError:
        issues.append('invalid_schema')
    if verdict is not None:
        if verdict['uncertain']:
            issues.append('judge_uncertain')
        if verdict['i'] == 1:
            issues.append('impossible_instruction_level_for_two_checks')
        if verdict['critical_error'] and verdict['c'] >= 2:
            issues.append('critical_error_inconsistent_with_correctness')
        # These labels enforce evidence availability, not its semantic truth.
        for axis, label in (('c', 'C'), ('cov', 'Cov'), ('i', 'I'), ('cl', 'Cl')):
            if verdict[axis] < 3 and not re.search(r'\b'+label+r'\s*:\s*[^;\s]', verdict['reason'], re.I):
                issues.append('missing_axis_evidence_'+axis)
        check = packet['word_limit_check']
        if check and not check['passed'] and verdict['i'] == 3:
            issues.append('judge_disagrees_with_word_limit')
        structure = packet['json_structure']
        if structure and verdict['cov'] != structure['coverage_level']:
            issues.append('judge_disagrees_with_json_coverage')
    return {'verdict': verdict, 'eligibility_issues': issues,
            'Q_IA': q_value(verdict) if verdict is not None and not issues else None}


def prepare(folder, source):
    source = Path(source).resolve()
    assignments, checks, unresolved, _ = summarize.evidence_rows(source)
    if unresolved or len(checks) != 200 or any(not r['protocol_integrity_ok'] for r in checks):
        raise ValueError('P1 capture must be complete and intact.')
    cases = {c['id']: c for c in json.loads((source/'p1.cases.json').read_text())['cases']}
    events = capture.read_lines(source/'capture-journal.jsonl')
    originals = {e['assignment_id']: e['result'] for e in events if e['event'] == 'result'}
    control_dir = ROOT/'data/experiment/judge_controls'
    control_plan = json.loads((control_dir/'plan.json').read_text())
    controls = judge.evaluate_plan([e['row'] for e in capture.read_lines(control_dir/'journal.jsonl')
                                    if e['event'] == 'result'])
    if (control_plan['source_sha256'] != cfg.sha(judge.__file__)
            or controls != json.loads((control_dir/'result.json').read_text()) or not controls['passed']):
        raise ValueError('Original judge controls or judge source differ.')
    rows = [r for r in checks if r['task'] in FAMILIES]
    random.Random(4203).shuffle(rows)
    packets, mapping = [], []
    for index, row in enumerate(rows):
        case = cases[row['case_id']]
        response = originals[row['assignment_id']]['response']
        if not response or not row['has_text']:
            raise ValueError('Missing response; prepare an explicit missing record instead.')
        reference = {k: case[k] for k in ('expected_points', 'critical_errors', 'format_checks')}
        if 'expected_json' in case:
            reference['expected_json'] = case['expected_json']
        count = word_count(response)
        prompt = json.dumps({'prompt': case['prompt'], 'response': response,
                             'reference': reference, 'rubric_rules': RULES,
                             'objective_word_count': count}, ensure_ascii=False)
        blind_id = f'OPEN-{index+1:03d}'
        packets.append({'blind_id': blind_id, 'prompt': prompt,
                        'response_sha256': digest_text(response),
                        'word_limit_check': length_check(case, count),
                        'json_structure': row['reference_check']})
        mapping.append({**{k: row[k] for k in ('assignment_id', 'case_id', 'generator_slot', 'task',
                        'semantic_group', 'previous_development_exposure')},
                        'blind_id': blind_id, 'response_sha256': digest_text(response)})
    if len(packets) != 120:
        raise ValueError('Expected exactly 120 open-family P1 answers.')
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=False)
    capture.write_new(folder/'packets.json', packets)
    capture.write_new(folder/'mapping.json', mapping)
    sources = {str(path.relative_to(ROOT)): cfg.sha(path) for path in (
        Path(__file__), Path(judge.__file__), Path(capture.__file__), Path(cfg.__file__),
        Path(summarize.__file__), ROOT/'evaluation/experiment/rubric.py', ROOT/'catalogue.py',
        source/'manifest.json', source/'capture-journal.jsonl',
        source/'p1.cases.json', source/'RUBRIC.md', control_dir/'plan.json',
        control_dir/'journal.jsonl', control_dir/'result.json')}
    plan = {'version': 'p1-open-grading-v1', 'created_at': capture.now(),
            'code_commit': subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT, text=True).strip(),
            'split': 'P1', 'planned_calls': 120, 'families': list(FAMILIES), 'source_sha256': sources,
            'packet_sha256': cfg.sha(folder/'packets.json'), 'mapping_sha256': cfg.sha(folder/'mapping.json'),
            'judge': {'model': judge.MODEL, 'digest': judge.DIGEST, 'options': OPTIONS,
                      'system': judge.SYSTEM, 'schema': judge.Verdict.model_json_schema()},
            'rules': RULES, 'order_seed': 4203, 'human_reviews': 0, 'remote_calls': 0,
            'eligibility': 'Valid complete unchanged judge, verified context budget, non-uncertain verdict, '
                'evidence label for every axis below 3, no contradiction with explicit word limit or JSON coverage. '
                'With two checks I cannot be 1; a critical error cannot have C>=2. '
                'Otherwise Q_IA=null, original verdict retained; one attempt, no selective retry.',
            'interval': 'Descriptive percentile bootstrap of declared semantic-group means, 5000 samples, '
                'seed 4204, 95%; separately per model/family. Not a test of model superiority.',
            'limits': ['Small synthetic P1 includes prior development exposure.',
                       'Judge calibration covered limited correctness/critical-error controls only.',
                       'Grading prompt now contains rubric anchors; no claim that calibration validates all axes.',
                       'Reason labels and source hashes do not prove semantic correctness.',
                       'Code and reasoning are excluded; no retrospective generation changes.',
                       'Unknown financial/environmental metrics remain null; no runtime catalogue activation.']}
    capture.write_new(folder/'plan.json', plan)
    return plan


def load(folder):
    folder = Path(folder); plan = json.loads((folder/'plan.json').read_text())
    for name, sha in plan['source_sha256'].items():
        if cfg.sha(ROOT/name) != sha:
            raise ValueError('Grading source changed: '+name)
    for name, key in (('packets.json','packet_sha256'), ('mapping.json','mapping_sha256')):
        if cfg.sha(folder/name) != plan[key]:
            raise ValueError('Grading packets or identities changed.')
    return plan, json.loads((folder/'packets.json').read_text()), json.loads((folder/'mapping.json').read_text())


def pending(packets, events):
    expected = {p['blind_id'] for p in packets}; started = set(); results = {}
    for event in events:
        key = event['blind_id']
        if key not in expected:
            raise ValueError('Unexpected blind identity.')
        if event['event'] == 'started' and key not in started:
            started.add(key)
        elif event['event'] == 'result' and key in started and key not in results:
            results[key] = event['result']
        else:
            raise ValueError('Duplicate or unordered grading event.')
    if started-set(results) or any(r['outcome_unknown'] or not r['integrity_ok'] for r in results.values()):
        raise ValueError('Interrupted or uncertain attempt; manual recovery required, no replay.')
    return [p for p in packets if p['blind_id'] not in results]


def run(folder):
    folder = Path(folder)
    with capture.capture_lock():
        plan, packets, _ = load(folder)
        remaining = pending(packets, capture.read_lines(folder/'journal.jsonl'))
        active = ROOT/'data/experiment/active-attempt.json'
        with httpx.Client(base_url=cfg.BASE_URL, timeout=120, trust_env=False, follow_redirects=False) as client:
            for packet in remaining:
                before = judge.inspect(client)
                key = packet['blind_id']
                capture.write_new(active, {'assignment_id': key, 'journal': str((folder/'journal.jsonl').resolve()),
                                           'created_at': capture.now()})
                capture.append(folder/'journal.jsonl', {'event':'started','blind_id':key,'created_at':capture.now()})
                result = {'outcome_unknown': True, 'integrity_ok': False, 'raw': None, 'Q_IA': None,
                          'verdict': None, 'eligibility_issues': [], 'judge_metadata': before}
                try:
                    with capture.wall_timeout(120):
                        raw = client.post('/api/generate', json={'model': judge.MODEL, 'system': judge.SYSTEM,
                            'prompt':packet['prompt'], 'format':plan['judge']['schema'], 'stream':False,
                            'keep_alive':'5m', 'options':OPTIONS}).raise_for_status().json()
                    result['raw'] = raw
                    result['outcome_unknown'] = raw.get('done') is not True
                    result['integrity_ok'] = judge.inspect(client) == before and raw.get('model') == judge.MODEL
                    result.update(adjudicate(packet, raw))
                    if not result['integrity_ok']:
                        result['Q_IA'] = None
                except (ValueError, KeyError, httpx.HTTPError, TimeoutError) as error:
                    result['error'] = type(error).__name__
                capture.append(folder/'journal.jsonl', {'event':'result','blind_id':key,
                                                       'finished_at':capture.now(),'result':result})
                print(key, 'rated' if result['Q_IA'] is not None else 'unrated', flush=True)
                if result['outcome_unknown'] or not result['integrity_ok']:
                    raise ValueError('Unknown outcome or model drift; stopped without replay.')
                active.unlink()


def interval(rows):
    groups = {}
    for row in rows:
        if row['Q_IA'] is not None:
            groups.setdefault(row['semantic_group'], []).append(row['Q_IA'])
    values = [statistics.mean(v) for v in groups.values()]
    if not values:
        return {'mean':None,'groups':0,'lower':None,'upper':None}
    rng = random.Random(4204)
    draws = sorted(statistics.mean(rng.choices(values, k=len(values))) for _ in range(5000))
    return {'mean':statistics.mean(values),'groups':len(values),'lower':draws[124],'upper':draws[4874]}


def aggregate(rows):
    rated = [r for r in rows if r['Q_IA'] is not None]
    return {'planned':len(rows), 'attempted':sum(r['attempted'] for r in rows), 'rated':len(rated),
            'unrated':len(rows)-len(rated), 'Q_IA_mean':statistics.mean(r['Q_IA'] for r in rated) if rated else None,
            'critical_errors_among_rated':sum(r['verdict']['critical_error'] for r in rated),
            'critical_error_denominator':len(rated),
            'eligibility_issues':dict(Counter(issue for r in rows for issue in r['eligibility_issues'])),
            'declared_group_bootstrap_95':interval(rows)}


def report(folder):
    folder = Path(folder); plan, packets, mapping = load(folder)
    events = capture.read_lines(folder/'journal.jsonl')
    pending(packets, events)  # Reject ambiguous histories, including duplicate attempts.
    results = {e['blind_id']:e['result'] for e in events if e['event']=='result'}
    rows = [{**identity, 'attempted':identity['blind_id'] in results,
             **{k:results.get(identity['blind_id'],{}).get(k, [] if k=='eligibility_issues' else None)
                for k in ('Q_IA','verdict','eligibility_issues')}} for identity in mapping]
    summary = {'version':'p1-open-grading-v1', 'created_at':capture.now(), 'split':'P1',
               'plan_sha256':cfg.sha(folder/'plan.json'), 'journal_sha256':cfg.sha(folder/'journal.jsonl'),
               'source_journal_sha256':plan['source_sha256']['data/experiment/p1_prepared/capture-journal.jsonl'],
               'grading_code_commit':plan['code_commit'], 'judge_model':judge.MODEL,'judge_digest':judge.DIGEST,
               'summary':aggregate(rows),
               'models':{slot:{task:aggregate([r for r in rows if r['generator_slot']==slot and r['task']==task])
                              for task in FAMILIES} for slot in ('A','B')},
               'previous_exposure':{str(e).lower():aggregate([r for r in rows if r['previous_development_exposure']==e])
                                    for e in (True,False)},
               'human_reviews':0,'remote_calls':0,'P2_P3_inference_calls':0,
               'catalogue_activated':False,'limitations':plan['limits']}
    return summary, rows


def candidate(summary):
    if summary['summary']['attempted'] != 120:
        raise ValueError('Incomplete grading batch; do not export a catalogue candidate.')
    models = []
    for slot, ident, name in (('A','local-small','Llama 3.2 3.2B Q4_K_M'),
                              ('B','local-large','Qwen 2.5 7.6B Q4_K_M')):
        family = summary['models'][slot]
        models.append({'id':ident,'name':name,'location':'local',
                       'quality':{t:family[t]['Q_IA_mean'] if t in family else None for t in TASKS},
                       'quality_samples':{t:family[t]['rated'] if t in family else 0 for t in TASKS},
                       'eur_per_1k':None,'g_per_1k':None,
                       'evidence':{'quality':{'kind':'estimated','reference':'evaluation/evidence/p1-open-grading.json'},
                                   'cost':{'kind':'unknown'},'emissions':{'kind':'unknown'}}})
    return Catalogue.model_validate({'version':'p1-open-candidate-v1','mode':'empirical',
                                     'active_criteria':['quality','cost'],'models':models}).model_dump()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare','run','report'))
    parser.add_argument('folder', type=Path)
    args = parser.parse_args()
    if args.action == 'prepare':
        result = prepare(args.folder, ROOT/'data/experiment/p1_prepared')
        print(json.dumps({'planned':result['planned_calls'],'human_reviews':0,'remote_calls':0}))
    elif args.action == 'run':
        run(args.folder)
    else:
        summary, rows = report(args.folder)
        capture.write_new(args.folder/'result.json', summary)
        capture.write_new(args.folder/'grades.json', rows)
        capture.write_new(args.folder/'catalogue.candidate.json', candidate(summary))
        print(json.dumps(summary['summary'], ensure_ascii=False, indent=2))
