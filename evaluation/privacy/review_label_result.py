"""Reconcile a received label review without changing labels or executing models."""
from collections import Counter
import json
from pathlib import Path
import re
from evaluation.privacy import independent_review as m


def report(folder: Path | None = None):
    folder = Path(folder) if folder is not None else m.FOLDER
    plan = json.loads((folder / 'plan.json').read_text())
    preparation = json.loads(m.PUBLIC.read_text())
    for key in ('pack_id', 'source_commit', 'source_sha256', 'guard_sha256', 'tool_sha256'):
        if plan[key] != preparation[key]:
            raise ValueError('Prepared review identifiers differ.')
    if m.sha(m.SOURCE) != preparation['source_sha256'] or m.sha(m.GUARD) != preparation['guard_sha256'] or m.sha(m.__file__) != preparation['tool_sha256']:
        raise ValueError('Frozen dataset, detector or importer differs from the public preparation receipt.')
    for name, digest in plan['source_hashes'].items():
        if m.sha(m.ROOT / name) != digest:
            raise ValueError('A frozen review source changed.')
    form = folder / 'Revision_privacidad_TFM.html'
    if m.sha(form) != preparation['form_sha256']:
        raise ValueError('The blind form changed.')
    embedded = re.search(r'const pack=(.*?);\nconst fields=', form.read_text(), re.S)
    if embedded is None:
        raise ValueError('Blind form data absent.')
    pack = json.loads(embedded.group(1))
    if pack['pack_id'] != plan['pack_id'] or len(pack['cases']) != 32:
        raise ValueError('Blind form identifiers differ.')
    cases = {c['id']: c for c in json.loads(m.SOURCE.read_text())['cases']}
    if {r['id'] for r in pack['cases']} != set(plan['mapping']):
        raise ValueError('The private mapping differs from the blind form.')
    for row in pack['cases']:
        if row['prompt'] != cases[plan['mapping'][row['id']]]['prompt']:
            raise ValueError('The private mapping changes a prompt.')
    original = folder / 'annotations.json'
    annotations = json.loads(original.read_bytes())
    rows = m.validate(annotations, plan)
    stored = json.loads((folder / 'result.json').read_text())
    if stored != json.loads(m.RESULT.read_text()) or m.sha(original) != stored['annotations_sha256']:
        raise ValueError('Original annotations or aggregate receipt differ.')
    from runtime_privacy import inspect
    counts = Counter(tp=0, fp=0, tn=0, fn=0, uncertain=0, agreement_with_original=0)
    comparison = []
    for row in rows:
        case = cases[plan['mapping'][row['id']]]
        detected = inspect(case['prompt'], 'public', True)['sensitive_signal']
        if row['label'] == 'uncertain':
            counts['uncertain'] += 1
            outcome = 'uncertain'
        else:
            truth = row['label'] == 'protected'
            outcome = 'tp' if truth and detected else 'fn' if truth else 'fp' if detected else 'tn'
            counts[outcome] += 1
            counts['agreement_with_original'] += truth == case['protected_content']
        comparison.append({'id': row['id'], 'original_case_id': case['id'],
                           'label': row['label'], 'detected': detected, 'outcome': outcome})
    definitive = 32 - counts['uncertain']
    positives, predicted = counts['tp'] + counts['fn'], counts['tp'] + counts['fp']
    expected = {**counts, 'total_cases': 32, 'definitive_labels': definitive,
                'recall': counts['tp'] / positives if positives else None,
                'precision': counts['tp'] / predicted if predicted else None,
                'original_label_agreement': counts['agreement_with_original'] / definitive if definitive else None}
    if any(stored.get(k) != v for k, v in expected.items()):
        raise ValueError('Aggregate metrics differ from the original review.')
    if comparison != json.loads((folder / 'comparison.json').read_text()):
        raise ValueError('Per-case comparison differs from the original review.')
    required = {'reviewers': 1, 'pack_id': plan['pack_id'], 'source_commit': plan['source_commit'],
                'source_sha256': plan['source_sha256'], 'guard_sha256': plan['guard_sha256'],
                'reviewer_conditions_self_declared': True, 'identity_verified_by_tool': False,
                'original_set_externally_independent': False, 'global_transport_validated': False,
                'new_model_calls': 0, 'new_paid_calls': 0}
    if any(stored.get(k) != v for k, v in required.items()):
        raise ValueError('Review scope or source binding differs.')
    return {'version': 'privacy-label-review-reconciliation-v1', 'verified': True,
            'annotations_sha256': m.sha(original), 'result_sha256': m.sha(m.RESULT),
            'reconciliation_tool_sha256': m.sha(__file__),
            'form_sha256': preparation['form_sha256'], 'reviewers': 1,
            'conditions_self_declared': True, 'identity_verified': False,
            **expected, 'detector_refitted': False, 'new_model_calls': 0, 'new_paid_calls': 0}


if __name__ == '__main__':
    print(json.dumps(report(), ensure_ascii=False))
