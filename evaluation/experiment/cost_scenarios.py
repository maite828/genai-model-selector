"""Reanalyse original P1 timings under disclosed economic scenarios, offline.

No inference, wall-energy reconstruction, routing activation or acceptance receipt.
The SoC pilot is deliberately not joined to P1: it measured different windows.
"""
import argparse
from collections import Counter
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess

from catalogue import TASKS
from costing import read_assumptions,DEFAULT_ASSUMPTIONS
from evaluation.experiment import capture,configuration as cfg

ROOT=Path(__file__).resolve().parents[2]
POLICY=ROOT/'evaluation/experiment/cost-scenario.json'
FOLDER=ROOT/'data/experiment/p1_cost_scenarios'
VERSION='P1-cost-sensitivity-v1'


def finite(value,*,positive=False):
    if type(value) not in (int,float) or not math.isfinite(value) or value<0 or (positive and value==0):raise ValueError('Finite nonnegative observed value required.')
    return value


def validate_policy(policy):
    if policy.get('version')!='local-cost-scenario-v1':raise ValueError('Unknown economic protocol.')
    for grid,central in [('lifetime_active_hours_grid','central_lifetime_active_hours'),('power_watts_grid','central_power_watts')]:
        values=policy[grid]
        if not isinstance(values,list) or len(values)!=3 or len(set(values))!=3:raise ValueError('Three distinct sensitivity points required.')
        for value in values:finite(value,positive=True)
        if policy[central] not in values:raise ValueError('Central scenario outside grid.')
    if policy['hardware_fraction']!=1 or type(policy['hardware_fraction']) is not int or policy['residual_value_eur']!=0:raise ValueError('Frozen whole-device allocation and residual value required.')
    if any(policy[k] is not False for k in ('operational_local_assumptions_changed','measured_AC_cost_available','empirical_catalogue_activation_allowed','P2_P3_release_allowed')):raise ValueError('Scenarios cannot assert empirical acceptance.')


def economic_cost(seconds,*,watts,hardware_eur,lifetime_hours,tariff):
    for x in (seconds,watts,hardware_eur,lifetime_hours,tariff):finite(x,positive=True)
    seconds,watts,hardware,lifetime,rate=map(lambda x:Decimal(str(x)),(seconds,watts,hardware_eur,lifetime_hours,tariff))
    hours=seconds/Decimal(3600);kwh=watts*hours/1000
    electricity=kwh*rate;capital=hardware*hours/lifetime
    return {'scenario_energy_kwh':float(kwh),'scenario_electricity_eur':float(electricity),
            'scenario_amortization_eur':float(capital),'scenario_complete_eur':float(electricity+capital)}


def preprocess(cases,events,generators,output_maximum=512):
    if type(output_maximum) is not int or output_maximum!=512:raise ValueError('Original generation policy required.')
    if set(generators)!={'A','B'} or not cases or any(not key.startswith('P1-') for key in cases):raise ValueError('Original P1 and both generators required.')
    started=set();results={}
    for event in events:
        key=event['assignment_id']
        if event['event']=='started' and key not in started:started.add(key)
        elif event['event']=='result' and key in started and key not in results:results[key]=event
        else:raise ValueError('Duplicate or unordered original event.')
    if started!=set(results) or len(results)!=2*len(cases):raise ValueError('Incomplete original capture.')
    rows=[];pairs=set()
    for key,event in results.items():
        case=cases.get(event['case_id']);slot=event['generator_slot'];result=event['result']
        if case is None or slot not in generators or key!=event['case_id']+'-'+slot or (event['case_id'],slot) in pairs:raise ValueError('Original assignment identity mismatch.')
        pairs.add((event['case_id'],slot))
        if result['status']!='completed' or result['outcome_unknown'] or result['truncated'] or not result['protocol_integrity_ok'] or result['verified_digest']!=generators[slot]['digest']:raise ValueError('No filtering or substitution of failed/changed originals allowed.')
        duration=finite(result['wall_seconds'],positive=True);metrics=result['provider_metrics']
        native=[]
        for field in ('prompt_eval_count','eval_count'):
            n=metrics[field]
            if type(n) is not int or n<=0:raise ValueError('Native token observation missing or invalid.')
            native.append(n)
        if case['task'] not in TASKS:raise ValueError('Invalid P1 family.')
        surrogate=max(1,(len(case['prompt'])+3)//4)+output_maximum
        rows.append({'assignment_id':key,'case_id':event['case_id'],'generator_slot':slot,'task':case['task'],
                     'model_digest':result['verified_digest'],'response_sha256':hashlib.sha256(result['response'].encode()).hexdigest(),
                     'wall_seconds':duration,'planning_tokens':surrogate,'native_input_tokens':native[0],'native_output_tokens':native[1],
                     'measured_marginal_eur':None,'measured_complete_eur':None})
    return sorted(rows,key=lambda r:r['assignment_id'])


def aggregate(rows):
    if not rows:raise ValueError('Nonempty scenario group required.')
    seconds=sum(r['wall_seconds'] for r in rows);units=sum(r['planning_tokens'] for r in rows)
    total=sum(r['scenario_complete_eur'] for r in rows)
    return {'n':len(rows),'wall_seconds_sum':seconds,'wall_seconds_median':statistics.median(r['wall_seconds'] for r in rows),
            'planning_tokens_sum':units,'native_input_tokens_sum':sum(r['native_input_tokens'] for r in rows),
            'native_output_tokens_sum':sum(r['native_output_tokens'] for r in rows),
            'scenario_electricity_eur_sum':sum(r['scenario_electricity_eur'] for r in rows),
            'scenario_amortization_eur_sum':sum(r['scenario_amortization_eur'] for r in rows),
            'scenario_complete_eur_sum':total,'scenario_complete_eur_mean':total/len(rows),
            'pooled_eur_per_1k_planning_tokens':1000*total/units,
            'in_sample_envelope_eur_per_1k_planning_tokens':max(1000*r['scenario_complete_eur']/r['planning_tokens'] for r in rows)}


def build(rows,policy,assumptions):
    validate_policy(policy)
    hardware=assumptions['hardware_eur'];tariff=assumptions['electricity_eur_kwh']
    finite(hardware,positive=True);finite(tariff,positive=True)
    grid=[];baseline=[]
    for lifetime in policy['lifetime_active_hours_grid']:
        for watts in policy['power_watts_grid']:
            evaluated=[{**r,**economic_cost(r['wall_seconds'],watts=watts,hardware_eur=hardware,lifetime_hours=lifetime,tariff=tariff)} for r in rows]
            central=lifetime==policy['central_lifetime_active_hours'] and watts==policy['central_power_watts']
            if central:baseline=evaluated
            grid.append({'id':f'H{lifetime}-W{watts}','central':central,'lifetime_active_hours':lifetime,'assumed_AC_watts':watts,
                         'models':{slot:aggregate([r for r in evaluated if r['generator_slot']==slot]) for slot in ('A','B')}})
    return {'version':VERSION,'created_at':capture.now(),'record_count':len(rows),'scenarios':grid,
            'central_id':f'H{policy["central_lifetime_active_hours"]}-W{policy["central_power_watts"]}',
            'central_families':{slot:{t:aggregate([r for r in baseline if r['generator_slot']==slot and r['task']==t]) for t in TASKS} for slot in ('A','B')},
            'assumptions':{'hardware_eur_user_declared':hardware,'historical_electricity_eur_kwh_invoice_derived':tariff,
                           'lifetime_active_hours':policy['central_lifetime_active_hours'],'hardware_fraction':1,
                           'residual_value_eur':0,'assumed_AC_watts':policy['central_power_watts'],
                           'lifetime_and_power_are_analyst_scenarios_not_observations':True},
            'measured_marginal_eur':None,'measured_complete_eur':None,'full_TCO_measured':False,
            'cost_profiles_complete':False,'complete_cost_profiles_accepted':False,'catalogue_activated':False,'P2_P3_released':False,
            'new_model_calls':0,'P2_P3_content_parsed':False,'energy_sensor_data_joined_to_P1':False,
            'limitations':['Hypothetical AC power, lifetime and whole-device allocation; no actual power measurement or empirical cost-saving claim.',
                'P1 request wall time includes loading and transport, but excludes analyst/coordinator work and other operating costs.',
                'Historical invoice tariff is not verified for the experiment date; hardware price is user-declared, not invoice-verified.',
                'Planning tokens are a common input/output-budget surrogate, not native tokenizer counts or billed tokens.',
                'Maximum per-planning-token rate is an envelope fitted to P1 only, not a future budget guarantee or confidence interval.',
                'All sensitivity points use the same constant power/lifetime across models; ranking stability under these common assumptions cannot validate real model-dependent power.',
                'No SoC feasibility-pilot energy is extrapolated to P1, and no emissions factor is adopted.']},baseline


def prepare(folder=FOLDER):
    folder=Path(folder);source=ROOT/'data/experiment/p1_prepared';public=ROOT/'evaluation/evidence/p1-capture.json'
    receipt=json.loads(public.read_text());journal=source/'capture-journal.jsonl'
    if cfg.sha(journal)!=receipt['source_sha256']['journal']:raise ValueError('Original P1 journal changed.')
    protocol=json.loads((ROOT/'evaluation/experiment/local-protocol.json').read_text());material=source/'p1.cases.json'
    if cfg.sha(material)!=protocol['material_sha256']['p1.cases.json']:raise ValueError('P1 material changed.')
    cases={r['id']:r for r in json.loads(material.read_text())['cases']}
    if len(cases)!=100 or Counter(c['task'] for c in cases.values())!=Counter({t:20 for t in TASKS}):raise ValueError('Expected 100 balanced original P1 cases.')
    policy=json.loads(POLICY.read_text());validate_policy(policy)
    rows=preprocess(cases,capture.read_lines(journal),{r['slot']:r for r in protocol['generators']},protocol['generation']['options']['num_predict'])
    if len(rows)!=200:raise ValueError('Exactly 200 original request timings required.')
    # Keep private invoice/assumptions intact; no promotion of hypothetical inputs.
    assumptions=read_assumptions();result,baseline=build(rows,policy,assumptions)
    paths=[journal,material,public,POLICY,DEFAULT_ASSUMPTIONS,ROOT/'evaluation/experiment/local-protocol.json',Path(__file__),ROOT/'costing.py']
    plan={'version':VERSION,'created_at':capture.now(),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
          'source_sha256':{str(p.relative_to(ROOT)):cfg.sha(p) for p in paths},'no_inference':True,'hypotheses_H1_H2_confirmed':False}
    folder.mkdir(parents=True,exist_ok=False)
    capture.write_new(folder/'plan.json',plan);capture.write_new(folder/'preprocessed.json',rows);capture.write_new(folder/'baseline.json',baseline)
    result.update(source_commit=plan['source_commit'],source_sha256=plan['source_sha256'],plan_sha256=cfg.sha(folder/'plan.json'),preprocessed_sha256=cfg.sha(folder/'preprocessed.json'),baseline_sha256=cfg.sha(folder/'baseline.json'))
    capture.write_new(folder/'result.json',result)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=FOLDER);a=p.parse_args();r=prepare(a.output)
    print(json.dumps({'record_count':r['record_count'],'scenarios':len(r['scenarios']),'central_id':r['central_id'],'new_model_calls':0,'cost_profiles_complete':False}))
