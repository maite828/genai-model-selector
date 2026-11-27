from datetime import datetime,timedelta
import plistlib
import unittest
from energy import InvalidEnergyCapture,parse_powermetrics,summarize_window
from costing import account_local_run
from pathlib import Path
import tempfile


def sample(i=0,seconds=1):
    return {'is_delta':True,'elapsed_ns':int(seconds*1e9),
        'timestamp':datetime(2026,1,1)+timedelta(seconds=i),
        'private_hardware_metadata':'DO_NOT_COPY',
        'processor':{'cpu_power':1000.,'gpu_power':2000.,'ane_power':0.,'combined_power':3000.,
                     'cpu_energy':1000*seconds,'gpu_energy':2000*seconds,'ane_energy':0.},
        'gpu':{'gpu_energy':2000*seconds}}

def encode(*samples):return b'\0'.join(plistlib.dumps(s) for s in samples)


class EnergyTests(unittest.TestCase):
    def test_interval_averages_include_first_interval_and_do_not_double_count_gpu(self):
        result=parse_powermetrics(encode(sample(),sample(2,2)))
        self.assertEqual(result['duration_seconds'],3)
        self.assertEqual(result['energy_joules'],9)
        self.assertAlmostEqual(result['energy_kwh'],9/3_600_000)
        self.assertEqual(result['components_joules']['gpu'],6)
        self.assertNotIn('DO_NOT_COPY',str(result))
        self.assertEqual(result['evidence_kind'],'estimated')

    def test_missing_invalid_or_discontinuous_data_never_becomes_zero(self):
        bad=[]
        for path,value in [('cpu_power',None),('gpu_power',float('nan')),('combined_power',999),('cpu_energy',50000)]:
            s=sample()
            if value is None:del s['processor'][path]
            else:s['processor'][path]=value
            bad.append(s)
        s=sample();s['is_delta']=False;bad.append(s)
        s=sample();s['elapsed_ns']=0;bad.append(s)
        s=sample();s['elapsed_ns']=6e9;bad.append(s)
        for s in bad:
            with self.assertRaises(InvalidEnergyCapture):parse_powermetrics(encode(s))
        with self.assertRaises(InvalidEnergyCapture):parse_powermetrics(encode(sample(),sample(10)))
        with self.assertRaises(InvalidEnergyCapture):parse_powermetrics(encode(sample())+b'\0<partial')
        with self.assertRaises(InvalidEnergyCapture):parse_powermetrics(b'')

    def test_soc_estimate_never_becomes_electricity_bill(self):
        result=parse_powermetrics(encode(sample()))
        with tempfile.TemporaryDirectory() as tmp:
            cost=account_local_run(duration_seconds=1,energy=result,assumptions_path=Path(tmp)/'absent.json')
        self.assertIsNone(cost['marginal_eur'])
        self.assertIn('energy_boundary_not_whole_device_ac',cost['pending'])

    def test_partial_windows_are_not_scaled_or_filled_with_zero(self):
        result=parse_powermetrics(encode(*[sample(i) for i in range(8)]))
        start=result['intervals'][0]['end_unix_seconds']
        window=summarize_window(result,start,start+7)
        self.assertGreater(window['samples'],0)
        self.assertLess(window['coverage_fraction'],1)
        self.assertEqual(window['energy_joules'],3*window['covered_duration_seconds'])
        missing=summarize_window(result,start+100,start+110)
        self.assertIsNone(missing['energy_joules']);self.assertEqual(missing['coverage_fraction'],0)

    def test_independently_rounded_six_digit_fields_are_accepted(self):
        s=sample();p=s['processor']
        p.update(cpu_power=1000.04,gpu_power=10000.,combined_power=11000.,cpu_energy=1000,gpu_energy=10000)
        result=parse_powermetrics(encode(s))
        self.assertEqual(result['mean_watts'],11)
        p['combined_power']=11001.
        with self.assertRaises(InvalidEnergyCapture):parse_powermetrics(encode(s))
