import json
from pathlib import Path
import tempfile
import unittest
from costing import read_assumptions,account_local_run,attach_local_accounting
from resources import energy_from_samples

class CostAccountingTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory();self.addCleanup(self.folder.cleanup)
        self.path=Path(self.folder.name)/'assumptions.json'

    def config(self,**extra):
        # Fictitious round-number tariff; never the user's actual invoice.
        data={'schema_version':'local-cost-assumptions-v1','electricity':{
            'electricity_eur_kwh_including_printed_taxes':'0.22',
            'energy_price_eur_kwh_excluding_taxes':'0.2',
            'electricity_tax_fraction_as_printed':'0','vat_fraction_as_printed':'0.1',
            'evidence_kind':'synthetic-fixture'},'hardware_eur':1000,
            'lifetime_active_hours':None,'hardware_fraction':None,**extra}
        self.path.write_text(json.dumps(data));return data

    def energy(self,boundary):
        data=energy_from_samples([{'seconds':0,'watts':100},{'seconds':3600,'watts':100}],
              source='test-only',scope='synthetic fixture',evidence_kind='synthetic',maximum_gap_seconds=3600)
        return {**data,'measurement_boundary':boundary}

    def test_no_private_config_or_energy_never_means_zero(self):
        result=account_local_run(duration_seconds=10,assumptions_path=self.path)
        self.assertFalse(result['assumptions']['loaded'])
        self.assertIsNone(result['marginal_eur']);self.assertIsNone(result['complete_eur'])
        self.config()
        result=account_local_run(duration_seconds=10,assumptions_path=self.path)
        self.assertIsNone(result['hardware_amortization_eur'])
        self.assertEqual(result['hardware_eur'],1000)
        self.assertIsNone(result['hardware_fraction'])

    def test_soc_power_is_not_billed_as_whole_computer_energy(self):
        self.config(lifetime_active_hours=1000,hardware_fraction=1)
        result=account_local_run(duration_seconds=3600,energy=self.energy('soc_subsystems'),assumptions_path=self.path)
        self.assertIsNone(result['marginal_eur']);self.assertIsNone(result['complete_eur'])
        self.assertAlmostEqual(result['hardware_amortization_eur'],1)
        self.assertIn('energy_boundary_not_whole_device_ac',result['pending'])

    def test_wall_energy_and_explicit_amortization(self):
        self.config(lifetime_active_hours=1000,hardware_fraction=.5)
        result=account_local_run(duration_seconds=3600,energy=self.energy('whole_device_ac'),assumptions_path=self.path)
        self.assertAlmostEqual(result['marginal_eur'],.022)
        self.assertAlmostEqual(result['complete_eur'],.522)
        self.assertEqual(result['energy_evidence']['evidence_kind'],'synthetic')
        self.assertFalse(result['affects_routing_catalogue'])

    def test_mismatched_energy_window_rejected(self):
        self.config()
        with self.assertRaises(ValueError):account_local_run(duration_seconds=1,energy=self.energy('whole_device_ac'),assumptions_path=self.path)

    def test_stale_tariff_and_invalid_values_rejected(self):
        data=self.config();data['electricity']['electricity_eur_kwh_including_printed_taxes']='1'
        self.path.write_text(json.dumps(data))
        with self.assertRaises(ValueError):read_assumptions(self.path)
        for fields in [{'hardware_eur':True},{'hardware_fraction':2},{'lifetime_active_hours':0},{'hardware_eur':'NaN'}]:
            self.config(**fields)
            with self.assertRaises(ValueError):read_assumptions(self.path)

    def test_trace_never_contains_raw_settings_or_file_errors(self):
        self.path.write_text('{broken PRIVATE_SENTINEL')
        result={'execution':{'latency_ms':1500,'energy_kwh':None}}
        attach_local_accounting(result,assumptions_path=self.path)
        self.assertEqual(result['execution']['local_cost']['reason'],'invalid_or_unreadable_cost_settings')
        self.assertNotIn('PRIVATE_SENTINEL',json.dumps(result))
        self.config()
        attach_local_accounting(result,assumptions_path=self.path)
        cost=result['execution']['local_cost']
        self.assertEqual(cost['duration_seconds'],1.5)
        self.assertIsNone(cost['marginal_eur'])
        self.assertIsNone(cost['complete_eur'])
        attach_local_accounting({'execution':{}},assumptions_path=self.path)
