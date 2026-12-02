"""Bind the user-authorized approximate cost to a proposed, inactive catalogue."""
from copy import deepcopy
import json
from pathlib import Path
from catalogue import Catalogue,TASKS
from evaluation.experiment import capture,configuration as cfg,p1_completion,cost_scenarios

ROOT=cost_scenarios.ROOT


def propose(quality,cost):
    if quality['rated']!=200 or not quality['all_cells_twenty_rated']:raise ValueError('Complete bound P1 quality required.')
    if cost['version']!=cost_scenarios.VERSION or cost['record_count']!=200:raise ValueError('Original timing population required.')
    central=next(s for s in cost['scenarios'] if s['central'])
    if central['lifetime_active_hours']!=6000 or central['assumed_AC_watts']!=20:raise ValueError('Authorized reference scenario required.')
    candidate=deepcopy(quality['candidate']);candidate.update(version='P1-quality-modelled-cost-proposal-v1',active_criteria=['quality','cost'])
    rates={}
    for model,slot in zip(candidate['models'],('A','B'),strict=True):
        if model['id']!={'A':'local-small','B':'local-large'}[slot] or any(model['quality_samples'][t]!=20 for t in TASKS):raise ValueError('Original generator profile differs.')
        metrics=central['models'][slot]
        if metrics['n']!=100:raise ValueError('One hundred timings per generator required.')
        # A conservative P1 envelope is used for planning, not the pooled mean.
        rate=metrics['in_sample_envelope_eur_per_1k_planning_tokens']
        cost_scenarios.finite(rate,positive=True);rates[model['id']]=rate
        model['eur_per_1k']=rate;model['g_per_1k']=None
        model['evidence']['cost']={'kind':'estimated','reference':'evaluation/evidence/local-cost-scenarios.json'}
        model['evidence']['emissions']={'kind':'unknown','reference':None}
    return Catalogue.model_validate(candidate),rates


def export():
    folder=cost_scenarios.FOLDER;cost=json.loads((folder/'result.json').read_text())
    for name,h in cost['source_sha256'].items():
        if cfg.sha(ROOT/name)!=h:raise ValueError('Economic scenario source changed.')
    quality=p1_completion.selected()
    if quality is None:raise ValueError('Verified P1 quality selection required.')
    catalogue,rates=propose(quality,cost)
    receipt={'version':'approximate-local-cost-adoption-v1','created_at':capture.now(),
             'authorization':'User requested an approximate consumption/cost on 2026-12-02; no measured consumption or personal review is asserted.',
             'central_assumed_AC_watts':20,'central_lifetime_active_hours':6000,
             'rate_policy':'maximum observed P1 scenario cost / planning-token budget, times 1000; not a future guarantee',
             'eur_per_1k_planning_tokens':rates,'scenario_result_sha256':cfg.sha(folder/'result.json'),
             'quality_selection_sha256':cfg.sha(ROOT/'data/experiment/quality-selection.json'),
             'proposal_sha256':catalogue.digest,'source_sha256':cfg.sha(Path(__file__)),
             'observed_cost_claimed':False,'catalogue_activated':False,'P2_P3_released':False}
    capture.write_new(folder/'catalogue.proposed.json',catalogue.model_dump(mode='json'))
    capture.write_new(folder/'adopted-approximation.json',receipt)
    return receipt


if __name__=='__main__':print(json.dumps(export(),ensure_ascii=False))
