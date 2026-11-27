"""Strict reader for the observed Apple-Silicon powermetrics plist schema.

Power fields are interval averages in mW; elapsed_ns is the actual interval.
Raw device metadata is never copied into the summary. CPU/GPU/ANE estimates
are not whole-computer AC electricity or per-process attribution.
"""
from datetime import datetime,timezone
import hashlib
import math
import plistlib
from pathlib import Path
from xml.parsers.expat import ExpatError


class InvalidEnergyCapture(ValueError):
    pass


def _number(value):
    if type(value) not in (int,float) or not math.isfinite(value) or value<0:
        raise InvalidEnergyCapture('Invalid or absent numerical sensor field')
    return value


def _rounding_bound(value):
    # The installed Apple formatter uses C %g: six significant digits.
    # Each independently printed real may differ by half its last decimal unit.
    return .5*10**(math.floor(math.log10(value))-5) if value>0 else 0


def parse_powermetrics(raw):
    if not isinstance(raw,bytes) or not raw or len(raw)>50_000_000:
        raise InvalidEnergyCapture('Empty or oversized sensor capture')
    chunks=[part.strip() for part in raw.split(b'\0') if part.strip()]
    intervals=[];previous=None
    for chunk in chunks:
        try:
            sample=plistlib.loads(chunk)
            if sample.get('is_delta') is not True or sample.get('invalid') is True:
                raise InvalidEnergyCapture('Non-delta or invalid sensor sample')
            elapsed=_number(sample.get('elapsed_ns'))/1e9
            if not 0<elapsed<=5:raise InvalidEnergyCapture('Invalid or excessively long sample interval')
            stamp=sample.get('timestamp')
            if not isinstance(stamp,datetime):raise InvalidEnergyCapture('Missing sample timestamp')
            if previous is not None:
                delta=(stamp-previous).total_seconds()
                if delta<0 or abs(delta-elapsed)>1.5:
                    raise InvalidEnergyCapture('Discontinuous or unordered capture')
            previous=stamp
            processor=sample['processor']
            if processor.get('invalid') is True:raise InvalidEnergyCapture('Invalid processor sample')
            power={k:_number(processor.get(k+'_power')) for k in ['cpu','gpu','ane']}
            combined=_number(processor.get('combined_power'))
            rounding_bound=sum(_rounding_bound(v) for v in power.values())+_rounding_bound(combined)+1e-6
            if abs(sum(power.values())-combined)>rounding_bound:
                raise InvalidEnergyCapture('Combined power disagrees with component sum')
            # Independent dimensional check using the observed integer mJ fields.
            for k in power:
                mj=_number(processor.get(k+'_energy'))
                if abs(power[k]*elapsed-mj)>max(1.1,mj*.002):
                    raise InvalidEnergyCapture('Power, interval and energy units disagree')
            intervals.append({'end_unix_seconds':stamp.replace(tzinfo=timezone.utc).timestamp(),'duration_seconds':elapsed,'watts':combined/1000,
                              'components_watts':{k:v/1000 for k,v in power.items()}})
        except (KeyError,TypeError,AttributeError,OverflowError,plistlib.InvalidFileException,ExpatError) as error:
            raise InvalidEnergyCapture('Unsupported or malformed sensor schema') from None
    if not intervals:raise InvalidEnergyCapture('No complete sensor samples')
    duration=sum(x['duration_seconds'] for x in intervals)
    joules=sum(x['watts']*x['duration_seconds'] for x in intervals)
    return {'source':'Apple powermetrics; cpu_power,gpu_power,ane_power',
        'source_sha256':hashlib.sha256(raw).hexdigest(),'parser_version':'powermetrics-plist-v2',
        'evidence_kind':'estimated','measurement_boundary':'soc_subsystems',
        'scope':'whole-host CPU+GPU+ANE only; not per-process, not whole-device AC',
        'integration':'sum of interval-average watts multiplied by actual interval seconds',
        'samples':len(intervals),'duration_seconds':duration,'energy_joules':joules,
        'energy_kwh':joules/3_600_000,'mean_watts':joules/duration,
        'components_joules':{k:sum(x['components_watts'][k]*x['duration_seconds'] for x in intervals) for k in ['cpu','gpu','ane']},
        'intervals':intervals,'accuracy_independently_validated':False,
        'limitations':['Apple software power estimates; sensor accuracy is not calibrated.',
                       'Other applications contribute; no automatic attribution to Ollama.',
                       'Excludes other components and power-supply losses.',
                       'Not directly billable household electricity.']}


def read_powermetrics(path):
    return parse_powermetrics(Path(path).read_bytes())


def summarize_window(capture, start_unix, end_unix, *, timestamp_uncertainty_seconds=1):
    start=_number(start_unix);end=_number(end_unix)
    uncertainty=_number(timestamp_uncertainty_seconds)
    if end<=start:raise InvalidEnergyCapture('Invalid workload window')
    selected=[s for s in capture['intervals']
              if s['end_unix_seconds']-s['duration_seconds']-uncertainty>=start
              and s['end_unix_seconds']+uncertainty<=end]
    duration=sum(s['duration_seconds'] for s in selected)
    joules=sum(s['watts']*s['duration_seconds'] for s in selected)
    return {'requested_duration_seconds':end-start,'covered_duration_seconds':duration,
            'coverage_fraction':duration/(end-start),'samples':len(selected),
            'energy_joules':joules if selected else None,'energy_kwh':joules/3_600_000 if selected else None,
            'evidence_kind':'estimated','measurement_boundary':'soc_subsystems',
            'timestamp_uncertainty_seconds':uncertainty,'edge_intervals_excluded':True,
            'scope':'CPU+GPU+ANE host estimates during fully enclosed sample intervals only; not an entire-request estimate',
            'attribution':'all host activity; no claim of exclusive model or process energy',
            'marginal_electricity_eur':None}
