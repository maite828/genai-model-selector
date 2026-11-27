"""Private cost assumptions and explicit boundaries for local accounting.

No assumption file or missing energy is ever interpreted as a free execution.
This accounting does not update the routing catalogue or its budget estimates.
"""
import json
import math
from pathlib import Path
from decimal import Decimal, InvalidOperation
from resources import calculate_cost

DEFAULT_ASSUMPTIONS=Path(__file__).resolve().parent/'data'/'local_cost_assumptions.json'


def number(value, *, positive=False, fraction=False):
    if value is None:return None
    if isinstance(value,bool):raise ValueError('Invalid numerical assumption')
    try:
        parsed=Decimal(str(value))
    except (InvalidOperation,ValueError):raise ValueError('Invalid numerical assumption') from None
    if not parsed.is_finite() or parsed<0 or (positive and parsed==0) or (fraction and parsed>1):
        raise ValueError('Invalid numerical assumption')
    result=float(parsed)
    if not math.isfinite(result):raise ValueError('Invalid numerical assumption')
    return result


def read_assumptions(path=None):
    path=Path(path) if path is not None else DEFAULT_ASSUMPTIONS
    if not path.exists():return {'loaded':False,'electricity_eur_kwh':None,'hardware_eur':None,
                                'lifetime_active_hours':None,'hardware_fraction':None,'electricity_evidence_kind':None}
    data=json.loads(path.read_text())
    if not isinstance(data,dict):raise ValueError('Cost settings must be an object')
    if data.get('schema_version')!='local-cost-assumptions-v1':raise ValueError('Unknown cost assumption schema')
    electricity=data.get('electricity',{})
    if not isinstance(electricity,dict):raise ValueError('Electricity settings must be an object')
    tariff=number(electricity.get('electricity_eur_kwh_including_printed_taxes'))
    # Recheck invoice arithmetic instead of trusting a stale derived value.
    fields=['energy_price_eur_kwh_excluding_taxes','electricity_tax_fraction_as_printed','vat_fraction_as_printed']
    if tariff is not None and all(electricity.get(k) is not None for k in fields):
        base,tax,vat=[Decimal(str(number(electricity[k]))) for k in fields]
        computed=base*(1+tax)*(1+vat)
        if abs(Decimal(str(tariff))-computed)>Decimal('0.000000000001'):
            raise ValueError('Inconsistent invoice-derived tariff')
    return {'loaded':True,'electricity_eur_kwh':tariff,
            'hardware_eur':number(data.get('hardware_eur')),
            'lifetime_active_hours':number(data.get('lifetime_active_hours'),positive=True),
            'hardware_fraction':number(data.get('hardware_fraction'),fraction=True),
            'electricity_evidence_kind':electricity.get('evidence_kind')}


def account_local_run(*, duration_seconds, energy=None, assumptions_path=None):
    assumptions=read_assumptions(assumptions_path)
    duration_seconds=number(duration_seconds)
    if duration_seconds is None:raise ValueError('Observed duration required')
    pending=[]
    if energy is None:pending.append('energy_not_measured')
    # SoC subsystem estimates cannot be multiplied by an AC household tariff and
    # presented as the cost of electricity drawn by the whole computer.
    billable=energy if energy is not None and energy.get('measurement_boundary')=='whole_device_ac' else None
    if energy is not None and billable is None:pending.append('energy_boundary_not_whole_device_ac')
    if billable is not None:
        sample_duration=number(billable.get('duration_seconds'),positive=True)
        if sample_duration is None or abs(sample_duration-duration_seconds)>max(.01,duration_seconds*.01):
            raise ValueError('Energy and execution windows do not match')
    for key in ['electricity_eur_kwh','hardware_eur','lifetime_active_hours','hardware_fraction']:
        if assumptions[key] is None:pending.append(key+'_unknown')
    amortization_ready=all(assumptions[k] is not None for k in ['hardware_eur','lifetime_active_hours','hardware_fraction'])
    result=calculate_cost(duration_seconds=duration_seconds,energy=billable,
        electricity_eur_kwh=assumptions['electricity_eur_kwh'],
        hardware_eur=assumptions['hardware_eur'] if amortization_ready else None,
        lifetime_active_hours=assumptions['lifetime_active_hours'] if amortization_ready else None,
        hardware_fraction=assumptions['hardware_fraction'] if amortization_ready else 1)
    result['hardware_fraction']=assumptions['hardware_fraction']
    result['hardware_eur']=assumptions['hardware_eur']
    result.update(assumptions=assumptions,pending=pending,
                  energy_observation=energy,accounting_version='local-cost-accounting-v1',
                  scope='local generation window only; excludes analysis agent, idle time outside window, labour and other operating costs',
                  affects_routing_catalogue=False)
    return result


def attach_local_accounting(result, *, assumptions_path=None):
    execution=result.get('execution') or {}
    duration_ms=execution.get('latency_ms')
    if duration_ms is None:
        execution['local_cost']={'status':'not_computable','reason':'generation_duration_unknown',
                                 'marginal_eur':None,'complete_eur':None}
    else:
        try:
            execution['local_cost']=account_local_run(duration_seconds=number(duration_ms)/1000,
                                                      assumptions_path=assumptions_path)
        except (ValueError,OSError):
            execution['local_cost']={'status':'not_computable','reason':'invalid_or_unreadable_cost_settings',
                                     'marginal_eur':None,'complete_eur':None}
    result['execution']=execution
