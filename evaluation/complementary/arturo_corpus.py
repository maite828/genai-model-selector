"""Read-only audit of a received complementary corpus, never a new core capture."""
import ast
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'data/complementary/arturo-2026-12-06'
RESULT = ROOT / 'evaluation/evidence/arturo-corpus.json'
EXPECTED = {'P1': 90, 'P2': 45, 'P3': 150, 'piloto': 30}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def unique(values, name):
    if len(values) != len(set(values)):
        raise ValueError('Duplicate ' + name)


def audit(folder=DATA):
    folder = Path(folder)
    if not (folder / 'input-manifest.json').is_file():
        return {'ready': False, 'reason': 'Private complementary originals unavailable',
                'new_model_calls': 0, 'new_paid_calls': 0}
    manifest = json.loads((folder / 'input-manifest.json').read_text())
    for name, digest in manifest['files'].items():
        path = (folder / name).resolve()
        if not path.is_relative_to(folder.resolve()) or sha(path) != digest:
            raise ValueError('Received file integrity mismatch')
    corpus = folder / 'corpus'
    rows = []
    partitions = {}
    for path in sorted((corpus / 'particiones').glob('*.jsonl')):
        part = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        name = path.stem.split('_')[0]
        assert name in EXPECTED and len(part) == EXPECTED[name]
        assert all(row['particion'] == name for row in part)
        partitions[name] = {'requests': len(part),
                            'families': dict(sorted(Counter(r['familia'] for r in part).items())),
                            'sensitive': sum(r['sensibilidad'] == 'sensible' for r in part)}
        rows.extend(part)
    assert set(partitions) == set(EXPECTED) and len(rows) == 315
    unique([r['id'] for r in rows], 'IDs')
    unique([(r['fuente'], r['ref_fuente']) for r in rows], 'source references')
    unique([r['enunciado_original'] for r in rows], 'original prompts')
    original_rows = [json.loads(line) for line in (corpus / 'preguntas.jsonl').read_text().splitlines() if line.strip()]
    unique([r['id'] for r in original_rows], 'original IDs')
    originals = {r['id']: r for r in original_rows}
    assert set(originals) == {r['id'] for r in rows}
    assert all(originals[r['id']]['enunciado'] == r['enunciado_original'] for r in rows)
    with (corpus / 'etiquetado/etiquetas_finales.csv').open(encoding='utf-8-sig') as file:
        labels = list(csv.DictReader(file, delimiter=';'))
    assert set(labels[0]) == {'id', 'sensibilidad_final'}
    unique([r['id'] for r in labels], 'label IDs')
    label_map = {r['id']: r['sensibilidad_final'] for r in labels}
    assert set(label_map) == set(originals)
    assert all(label_map[r['id']] == r['sensibilidad'] for r in rows)
    test_counts = {}
    for path in sorted((corpus / 'pruebas_codigo').glob('*.py')):
        tree = ast.parse(path.read_text())
        test_counts[path.stem.removesuffix('_test')] = sum(
            isinstance(n, ast.FunctionDef) and n.name.startswith('test_') for n in tree.body)
    assert set(test_counts) == {r['id'] for r in rows if r['familia'] == 'codigo'}
    assert len(test_counts) == 105 and sum(test_counts.values()) == 318
    from runtime_privacy import inspect, SHA
    previous = json.loads((folder / 'guard-diagnostic.json').read_text())
    assert previous['guard_sha256'] == SHA
    diagnostic = []
    for row in sorted(rows, key=lambda r: r['id']):
        if row['particion'] not in ('P1', 'piloto'):
            continue
        value = inspect(row['enunciado'], 'public', True)
        truth = row['sensibilidad'] == 'sensible'
        signal = value['sensitive_signal']
        diagnostic.append({'id': row['id'], 'partition': row['particion'],
                           'kind': ('TP' if signal else 'FN') if truth else ('FP' if signal else 'TN'),
                           'rules': [r['rule'] for r in value['findings']]})
    earlier = {r['id']: {k: r[k] for k in ('id', 'partition', 'kind', 'rules')} for r in previous['rows']}
    assert {r['id']: r for r in diagnostic} == earlier
    calibration = json.loads((folder / 'reference-calibration.json').read_text())
    reference = [r for r in calibration['rows'] if 'id' in r]
    valid_ids = {r['id'] for r in rows if r['familia'] == 'codigo' and r['particion'] in ('P1', 'piloto')}
    assert len(reference) == 40 and {r['id'] for r in reference} == valid_ids
    passed_assertions = 0
    for row in reference:
        passed, total = map(int, row['stdout'].split('/'))
        assert row['returncode'] == 0 and not row['stderr'] and passed == total == test_counts[row['id']]
        passed_assertions += passed
    return {'version': 'arturo-complementary-audit-v1', 'ready': True,
            'received_date_local': '2026-12-06', 'source_archive_sha256': manifest['archive_sha256'],
            'companion_document_sha256': manifest['companion_document_sha256'],
            'input_manifest_sha256': sha(folder / 'input-manifest.json'),
            'requests': 315, 'partitions': partitions, 'unique_ids': True,
            'exact_source_and_prompt_duplicates': 0, 'semantic_independence_validated': False,
            'final_labels': 315, 'original_rater_columns_available': False, 'kappa_verified': False,
            'test_files': 105, 'test_functions': 318,
            'reference_calibration': {'cases': 40, 'passed_cases': 40,
                                      'passed_assertions': passed_assertions,
                                      'partitions': ['P1', 'piloto'],
                                      'record_sha256': sha(folder / 'reference-calibration.json'),
                                      'pinned_image': calibration['pinned_image'],
                                      'network_disabled': True, 'replayed_during_audit': False},
            'guard_diagnostic': {'cases': len(diagnostic), 'guard_sha256': SHA,
                                 'confusion': {kind: sum(r['kind'] == kind for r in diagnostic) for kind in ('TP', 'FN', 'FP', 'TN')},
                                 'discrepancies': [r for r in diagnostic if r['kind'] in ('FP', 'FN')],
                                 'independent_annotation': False, 'detector_refitted': False},
            'new_model_calls': 0, 'new_paid_calls': 0, 'human_reviews_during_audit': 0,
            'core_changed': False, 'P2_P3_detector_or_reference_execution': False,
            'scope': 'Complementary diagnostic after core completion; supplied labels, not independent validation. '
                     'P3 metadata and syntax only. No generator quality scores or transfer to core.'}


if __name__ == '__main__':
    import sys
    def deny_network(event, details):
        if event == 'socket.connect':
            raise RuntimeError('Network is not used for corpus auditing')
    sys.addaudithook(deny_network)
    print(json.dumps(audit(), ensure_ascii=False, indent=2))
