"""Explicit resource observations and cost arithmetic, never guessed energy."""
import math
import os
from pathlib import Path
import platform
import re
import resource
import shutil
import subprocess
import time


def snapshot():
    value={'observed_at_unix':time.time(),'platform':platform.system(),
           'cpu_count':os.cpu_count(),'free_disk_bytes':shutil.disk_usage(Path(__file__).parent).free,
           'process_peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if platform.system()=='Darwin' else 1024),
           'memory_available_bytes':None,'memory_total_bytes':None,'vm_pages':None,
           'scope':'host snapshot; application RSS excludes the external Ollama process'}
    try:
        if platform.system()=='Darwin':
            value['memory_total_bytes']=int(subprocess.check_output(['/usr/sbin/sysctl','-n','hw.memsize'],text=True,timeout=2))
            raw=subprocess.check_output(['/usr/bin/vm_stat'],text=True,timeout=2)
            size=int(re.search(r'page size of (\d+) bytes',raw).group(1))
            pages={k.strip():int(v) for k,v in re.findall(r'^([^:\n]+):\s+(\d+)\.',raw,re.M)}
            value['vm_pages']={'page_size_bytes':size,'free_pages':pages.get('Pages free'),
                               'inactive_pages':pages.get('Pages inactive'),'speculative_pages':pages.get('Pages speculative')}
            # Free/inactive pages are not equated with actual available memory.
        elif Path('/proc/meminfo').exists():
            fields={k:int(v)*1024 for k,v in re.findall(r'^(MemTotal|MemAvailable):\s+(\d+) kB',Path('/proc/meminfo').read_text(),re.M)}
            value.update(memory_total_bytes=fields.get('MemTotal'),memory_available_bytes=fields.get('MemAvailable'))
    except (OSError,ValueError,AttributeError,subprocess.SubprocessError):
        value['memory_observation_error']=True
    return value


def generation_timings(data):
    result={}
    for key in ['total_duration','load_duration','prompt_eval_duration','eval_duration']:
        value=data.get(key)
        result[key+'_ms']=value/1_000_000 if type(value) is int and value>=0 else None
    return result


def energy_from_samples(samples, *, source, scope, evidence_kind, maximum_gap_seconds=5):
    """Integrate explicitly supplied power readings. No sensor compatibility claim."""
    if not source or not scope or evidence_kind not in ('measured','estimated','synthetic'):
        raise ValueError('Source, scope and evidence kind are required.')
    if len(samples)<2:raise ValueError('At least two timestamped power samples are required.')
    if not math.isfinite(maximum_gap_seconds) or maximum_gap_seconds<=0:raise ValueError('Invalid gap limit.')
    for point in samples:
        if set(point)!={'seconds','watts'} or any(type(point[k]) not in (float,int) or not math.isfinite(point[k]) for k in point):
            raise ValueError('Finite numerical timestamp and power required.')
        if point['watts']<0:raise ValueError('Power cannot be negative.')
    joules=0
    for a,b in zip(samples,samples[1:]):
        dt=b['seconds']-a['seconds']
        if not 0<dt<=maximum_gap_seconds:raise ValueError('Missing, unordered or excessively separated readings.')
        joules+=(a['watts']+b['watts'])/2*dt
    return {'energy_kwh':joules/3_600_000,'duration_seconds':samples[-1]['seconds']-samples[0]['seconds'],
            'source':source,'scope':scope,'evidence_kind':evidence_kind,'integration':'trapezoidal',
            'samples':len(samples),'maximum_gap_seconds':maximum_gap_seconds}


def calculate_cost(*, duration_seconds, energy=None, electricity_eur_kwh=None,
                   hardware_eur=None, lifetime_active_hours=None, hardware_fraction=1.0):
    supplied=[duration_seconds,hardware_fraction]+[v for v in [electricity_eur_kwh,hardware_eur,lifetime_active_hours] if v is not None]
    if any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in supplied):raise ValueError('Invalid cost assumption.')
    if not 0<=hardware_fraction<=1 or lifetime_active_hours==0:raise ValueError('Invalid amortization assumptions.')
    if energy is not None and (not isinstance(energy,dict) or not energy.get('source') or not energy.get('scope') or energy.get('evidence_kind') not in ('measured','estimated','synthetic')):
        raise ValueError('Energy provenance and scope are required.')
    measured_energy=energy.get('energy_kwh') if energy else None
    if measured_energy is not None and (type(measured_energy) not in (int,float) or not math.isfinite(measured_energy) or measured_energy<0):raise ValueError('Invalid energy.')
    marginal=measured_energy*electricity_eur_kwh if measured_energy is not None and electricity_eur_kwh is not None else None
    amortization=hardware_eur/lifetime_active_hours*(duration_seconds/3600)*hardware_fraction if hardware_eur is not None and lifetime_active_hours else None
    return {'marginal_eur':marginal,'hardware_amortization_eur':amortization,
            'complete_eur':marginal+amortization if marginal is not None and amortization is not None else None,
            'energy_kwh':measured_energy,'electricity_eur_kwh':electricity_eur_kwh,
            'hardware_eur':hardware_eur,'lifetime_active_hours':lifetime_active_hours,
            'duration_seconds':duration_seconds,'hardware_fraction':hardware_fraction,
            'energy_evidence':energy,'scope':'electricity plus hardware amortization; excludes labour and other operating costs'}
