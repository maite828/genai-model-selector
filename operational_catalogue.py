"""Activate verified P1 references without releasing P2/P3 or claiming measured cost."""
import hashlib
import json
import os
from pathlib import Path

from catalogue import Catalogue, TASKS

ROOT = Path(__file__).resolve().parent
CATALOGUE_PATH = ROOT / 'config/catalogue.empirical.json'
RECEIPT_PATH = ROOT / 'evaluation/evidence/catalogue-activation.json'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(quality, proposal, protocol):
    data = proposal.model_dump(mode='json')
    data.update(version='P1-operational-estimated-cost-v1', calibration={
        'stage': 'P1_reference_pending_P2', 'quality_kind': 'AI_estimated',
        'assumed_ac_watts': 20, 'lifetime_active_hours': 6000, 'balanced_quality_weight': .5})
    for model, pin in zip(data['models'], protocol['generators'], strict=True):
        slot = pin['slot']
        model['local_binding'] = {k: pin[k] for k in ('name', 'digest')}
        model['local_binding']['reference_output_tokens'] = protocol['generation']['options']['num_predict']
        model['quality_intervals'] = {
            task: [quality['models'][slot][task]['declared_group_bootstrap_95'][key] for key in ('lower', 'upper')]
            for task in TASKS}
    return Catalogue.model_validate(data)


def activate():
    from evaluation.experiment import p1_completion, cost_profile
    folder = ROOT / 'data/experiment/p1_cost_scenarios'
    cost = json.loads((folder / 'result.json').read_text())
    adoption = json.loads((folder / 'adopted-approximation.json').read_text())
    for path, digest in cost['source_sha256'].items():
        if sha(ROOT / path) != digest:
            raise ValueError('Economic scenario source changed; activation refused.')
    if sha(folder / 'result.json') != adoption['scenario_result_sha256'] or sha(ROOT / 'data/experiment/quality-selection.json') != adoption['quality_selection_sha256']:
        raise ValueError('Adopted source receipt differs; activation refused.')
    if sha(Path(cost_profile.__file__)) != adoption['source_sha256']:
        raise ValueError('Cost proposal implementation changed.')
    quality = p1_completion.selected()
    if quality is None:
        raise ValueError('Verified complete quality profile required.')
    proposed, _ = cost_profile.propose(quality, cost)
    stored = Catalogue.model_validate_json((folder / 'catalogue.proposed.json').read_text())
    if proposed.digest != stored.digest or proposed.digest != adoption['proposal_sha256']:
        raise ValueError('The adopted proposal no longer matches the verified sources.')
    protocol_path = ROOT / 'evaluation/experiment/local-protocol.json'
    catalogue = build(quality, proposed, json.loads(protocol_path.read_text()))
    receipt = {
        'version': 'P1-operational-activation-v1', 'catalogue_sha256': catalogue.digest,
        'source_sha256': {'evaluation/experiment/local-protocol.json': sha(protocol_path),
                         'evaluation/evidence/p1-quality-ledger.json': sha(ROOT / 'evaluation/evidence/p1-quality-ledger.json'),
                         'evaluation/evidence/local-cost-scenarios.json': sha(ROOT / 'evaluation/evidence/local-cost-scenarios.json')},
        'private_proposal_sha256': proposed.digest,
        'quality_selection_sha256': adoption['quality_selection_sha256'],
        'scenario_result_sha256': adoption['scenario_result_sha256'],
        'catalogue_activated': True, 'cost_kind': 'estimated_scenario', 'measured_AC_energy': False,
        'human_reviews': 0, 'P2_P3_released': False,
        'limitations': ['Q_IA is an assisted assessment, not a probability of success or an independent personal review.',
                       'Bootstrap intervals describe the P1 sample; they do not establish calibration on future requests.',
                       '20 W and 6000 active hours are assumptions. No whole-device AC measurement is asserted.',
                       'Cost uses ceil(prompt characters / 4) + requested output budget, not native billing tokens.',
                       'Rates are a P1 scenario envelope, not a future cost guarantee; emissions remain unknown.',
                       'Balanced quality/cost weights are 0.5/0.5. Final P2/P3 protocol remains unfrozen.']}
    # Only aggregates, model pins and hashes are published; original packets stay private.
    CATALOGUE_PATH.write_text(json.dumps(catalogue.model_dump(mode='json'), ensure_ascii=False, indent=2)+'\n')
    RECEIPT_PATH.write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+'\n')
    return receipt


def use_operational_catalogue():
    """Official launchers select the activated catalogue; explicit overrides are preserved."""
    if os.getenv('TFM_CATALOG_PATH'):
        return
    if not CATALOGUE_PATH.exists() and not RECEIPT_PATH.exists():
        return
    catalogue = Catalogue.model_validate_json(CATALOGUE_PATH.read_text())
    receipt = json.loads(RECEIPT_PATH.read_text())
    if not catalogue.calibration or catalogue.digest != receipt['catalogue_sha256'] or receipt.get('catalogue_activated') is not True:
        raise ValueError('El catálogo activo no coincide con su evidencia. Revisa su integridad antes de iniciar.')
    for path, digest in receipt['source_sha256'].items():
        if sha(ROOT / path) != digest:
            raise ValueError('La evidencia del catálogo ha cambiado. Revisa su integridad antes de iniciar.')
    os.environ['TFM_CATALOG_PATH'] = str(CATALOGUE_PATH)


if __name__ == '__main__':
    print(json.dumps(activate(), ensure_ascii=False))
