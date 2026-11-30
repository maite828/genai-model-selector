"""Read-only P1 evidence summary; reference matches are not Q or semantic judgments."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from evaluation.experiment import capture, configuration as cfg
from evaluation.experiment.rubric import json_coverage, object_json


def value_match(actual, reference):
    """Strict typed reference comparison, numerical absolute tolerance from rubric v3."""
    if isinstance(reference, bool):
        return type(actual) is bool and actual == reference
    if type(reference) in (int, float):
        try:
            return (type(actual) in (int, float) and math.isfinite(actual)
                    and math.isclose(actual, reference, rel_tol=0, abs_tol=1e-9))
        except OverflowError:
            return False
    if isinstance(reference, list):
        return (isinstance(actual, list) and len(actual) == len(reference)
                and all(value_match(a, b) for a, b in zip(actual, reference)))
    if isinstance(reference, dict):
        return (isinstance(actual, dict) and actual.keys() == reference.keys()
                and all(value_match(actual[k], v) for k, v in reference.items()))
    return type(actual) is type(reference) and actual == reference


def reference_check(text, reference):
    actual = object_json(text)
    matching = [] if actual is None else [k for k, v in reference.items()
                                        if k in actual and value_match(actual[k], v)]
    return {
        **json_coverage(text, reference),
        'matching_reference_fields': matching,
        'all_reference_values_match': len(matching) == len(reference),
        'exact_keys': actual is not None and actual.keys() == reference.keys(),
        'comparison': 'typed equality; numeric abs_tol=1e-9 and rel_tol=0; strings literal',
        'scope': 'Reference match only. Nonmatching strings may be semantically equivalent; no Q assigned.'}


def distribution(values):
    values = sorted(v for v in values if type(v) in (int, float) and math.isfinite(v) and v >= 0)
    return {'n': len(values), 'minimum': min(values) if values else None,
            'median': statistics.median(values) if values else None,
            'maximum': max(values) if values else None,
            'sum': sum(values) if values else None}


def evidence_rows(folder):
    folder = Path(folder)
    protocol, assignments, manifest = capture.load_prepared(folder)
    start = json.loads((folder/'capture-start.json').read_text())
    if (start['prepared_manifest_sha256'] != cfg.sha(folder/'manifest.json')
            or start['environment']['capture_sha256'] != cfg.sha(capture.__file__)):
        raise ValueError('Capture manifest or source differs from the recorded run.')
    cases = {c['id']: c for c in json.loads((folder/'p1.cases.json').read_text())['cases']}
    expected = {r['assignment_id']: r for r in assignments}
    events = capture.read_lines(folder/'capture-journal.jsonl')
    started, finished, rows = set(), set(), []
    for event in events:
        key = event['assignment_id']
        if key not in expected:
            raise ValueError('Unexpected assignment in journal.')
        assignment = expected[key]
        if event['event'] == 'started':
            if key in started or event['expected_digest'] != assignment['expected_model_digest']:
                raise ValueError('Repeated attempt or changed digest.')
            started.add(key)
        elif event['event'] == 'result':
            if key not in started or key in finished:
                raise ValueError('Result without a unique started event.')
            if (event['case_id'] != assignment['case_id']
                    or event['generator_slot'] != assignment['generator_slot']):
                raise ValueError('Case or generator identity changed.')
            result = event['result']
            if (result['verified_digest'] != assignment['expected_model_digest']
                    or result['ollama_version'] != protocol['ollama_version']):
                raise ValueError('Result digest or service version changed.')
            case = cases[event['case_id']]
            text = result['response']
            rows.append({
                'assignment_id': key, 'case_id': event['case_id'],
                'generator_slot': event['generator_slot'], 'task': case['task'],
                'semantic_group': case['semantic_group'],
                'previous_development_exposure': case['provenance']['previous_development_exposure'],
                'status': result['status'], 'reason': result['reason'],
                'outcome_unknown': result['outcome_unknown'],
                'protocol_integrity_ok': result['protocol_integrity_ok'],
                'has_text': isinstance(text, str) and bool(text.strip()),
                'truncated': result['truncated'], 'wall_seconds': result['wall_seconds'],
                'provider_metrics': result['provider_metrics'],
                'resources_before': result['resources_before'], 'resources_after': result['resources_after'],
                'reference_check': reference_check(text, case['expected_json'])
                    if isinstance(text, str) and text.strip() and 'expected_json' in case
                    and result['protocol_integrity_ok'] else None,
                'Q_IA': None, 'functional_code_check': None})
            finished.add(key)
        else:
            raise ValueError('Unknown journal event.')
    return assignments, rows, started-finished, start


def aggregate(rows, planned):
    checks = [r['reference_check'] for r in rows if r['reference_check'] is not None]
    memory = [r[when] for r in rows for when in ('resources_before', 'resources_after')]
    return {
        'planned': planned, 'results': len(rows), 'not_attempted_or_unresolved': planned-len(rows),
        'statuses': dict(Counter(r['status'] for r in rows)),
        'reasons': dict(Counter(r['reason'] for r in rows if r['reason'])),
        'with_text': sum(r['has_text'] for r in rows),
        'truncated': sum(r['truncated'] for r in rows),
        'unknown_outcomes': sum(r['outcome_unknown'] for r in rows),
        'integrity_failures': sum(not r['protocol_integrity_ok'] for r in rows),
        'wall_seconds': distribution([r['wall_seconds'] for r in rows]),
        'provider_load_seconds': distribution([r['provider_metrics']['load_duration']/1e9
            for r in rows if type(r['provider_metrics'].get('load_duration')) is int]),
        'json_reference_checks': {
            'with_text_and_integrity': len(checks),
            'valid_object': sum(c['json_object_valid'] for c in checks),
            'all_reference_values_match': sum(c['all_reference_values_match'] for c in checks),
            'exact_keys': sum(c['exact_keys'] for c in checks),
            'full_structural_coverage': sum(c['coverage_level'] == 3 for c in checks)},
        'memory': {
            'installed_bytes_observed': sorted({m['memory_total_bytes'] for m in memory
                                              if m.get('memory_total_bytes') is not None}),
            'capture_process_peak_rss_bytes': distribution([m.get('process_peak_rss_bytes') for m in memory]),
            'available_bytes': distribution([m.get('memory_available_bytes') for m in memory]),
            'scope': 'Capture process RSS excludes Ollama; Darwin available RAM is not inferred from vm_stat.'}}


def summarize(folder):
    folder = Path(folder)
    assignments, rows, unresolved, start = evidence_rows(folder)
    cases = {c['id']: c for c in json.loads((folder/'p1.cases.json').read_text())['cases']}
    result = {
        'version': 'p1-capture-summary-v1', 'created_at': datetime.now(timezone.utc).isoformat(),
        'split': 'P1', 'capture_commit': start['environment']['commit'],
        'source_sha256': {'journal': cfg.sha(folder/'capture-journal.jsonl'),
                          'capture_start': cfg.sha(folder/'capture-start.json'),
                          'prepared_manifest': cfg.sha(folder/'manifest.json'),
                          'summary_code': cfg.sha(__file__)},
        'method_record_sha256': start['method_record_sha256'],
        'summary': aggregate(rows, len(assignments)),
        'unresolved_started_assignments': sorted(unresolved),
        'all_assignments_have_results': len(rows) == len(assignments) and not unresolved,
        'models': {slot: {
            'name': next(a['payload']['model'] for a in assignments if a['generator_slot'] == slot),
            'digest': next(a['expected_model_digest'] for a in assignments if a['generator_slot'] == slot),
            **aggregate([r for r in rows if r['generator_slot'] == slot],
                        sum(a['generator_slot'] == slot for a in assignments))} for slot in ('A', 'B')},
        'families': {task: {slot: aggregate([r for r in rows if r['task'] == task and r['generator_slot'] == slot],
                    sum(cases[a['case_id']]['task'] == task and a['generator_slot'] == slot for a in assignments))
                    for slot in ('A', 'B')} for task in sorted({c['task'] for c in cases.values()})},
        'previous_exposure': {str(exposed).lower(): aggregate([r for r in rows if r['previous_development_exposure'] == exposed],
                    sum(cases[a['case_id']]['provenance']['previous_development_exposure'] == exposed for a in assignments))
                    for exposed in (True, False)},
        'energy_joules': None, 'emissions_gco2e': None, 'complete_cost_eur': None,
        'Q_IA': None, 'human_reviews': 0, 'P2_P3_inference_calls': 0,
        'limitations': [
            'Completion and reference matching do not establish answer quality or absence of critical errors.',
            'Code functional evaluation and interpretative Q_IA are pending; capture does not change the catalogue.',
            'Literal strings are reference matches only; equivalent wording is not automatically marked incorrect.',
            'Timing includes model loading and host activity; no thermal-control or paired-speed-superiority claim.',
            'No energy sensor was attached to this batch. Unknown energy and costs remain null.',
            'Small synthetic P1 includes exposed development cases; it is not the independent final P3 test.']}
    return result, rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture_folder', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result, rows = summarize(args.capture_folder)
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output/'summary.json').write_text(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)+'\n')
    (args.output/'assignment-checks.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False, allow_nan=False)+'\n' for r in rows))
    print(json.dumps(result['summary'], ensure_ascii=False, indent=2))
