import unittest
from resources import calculate_cost,energy_from_samples,generation_timings,snapshot


class ResourceTests(unittest.TestCase):
    def test_integrated_power_and_amortization_have_correct_units(self):
        energy=energy_from_samples([{'seconds':0,'watts':100},{'seconds':3600,'watts':100}],
            source='synthetic-fixture',scope='whole device',evidence_kind='synthetic',maximum_gap_seconds=3600)
        self.assertAlmostEqual(energy['energy_kwh'],.1)
        cost=calculate_cost(duration_seconds=3600,energy=energy,electricity_eur_kwh=.2,hardware_eur=1000,lifetime_active_hours=1000)
        self.assertAlmostEqual(cost['marginal_eur'],.02);self.assertAlmostEqual(cost['complete_eur'],1.02)
        self.assertEqual(energy['evidence_kind'],'synthetic')

    def test_unknown_energy_or_assumptions_never_become_zero(self):
        cost=calculate_cost(duration_seconds=60,hardware_eur=1000,lifetime_active_hours=1000)
        self.assertIsNone(cost['marginal_eur']);self.assertIsNone(cost['complete_eur'])
        self.assertGreater(cost['hardware_amortization_eur'],0)
        self.assertIsNone(calculate_cost(duration_seconds=1)['hardware_amortization_eur'])

    def test_bad_sampling_and_nonfinite_numbers_are_rejected(self):
        for readings in [[],[{'seconds':0,'watts':1}], [{'seconds':0,'watts':1},{'seconds':0,'watts':1}],
                         [{'seconds':0,'watts':1},{'seconds':10,'watts':1}], [{'seconds':0,'watts':-1},{'seconds':1,'watts':1}]]:
            with self.assertRaises(ValueError):energy_from_samples(readings,source='x',scope='device',evidence_kind='measured')
        for kwargs in [{'duration_seconds':1,'energy':{'energy_kwh':1}},{'duration_seconds':float('nan')},{'duration_seconds':1,'hardware_fraction':2},{'duration_seconds':1,'lifetime_active_hours':0}]:
            with self.assertRaises(ValueError):calculate_cost(**kwargs)

    def test_ollama_timing_conversion_keeps_absent_and_invalid_unknown(self):
        self.assertEqual(generation_timings({'load_duration':2_000_000})['load_duration_ms'],2)
        self.assertIsNone(generation_timings({'total_duration':-1})['total_duration_ms'])
        self.assertIsNone(generation_timings({})['eval_duration_ms'])

    def test_host_snapshot_does_not_identify_users_or_claim_ollama_memory(self):
        data=snapshot()
        self.assertGreater(data['free_disk_bytes'],0)
        self.assertIn('excludes',data['scope'])
        self.assertNotIn('hostname',data);self.assertNotIn('username',data)
