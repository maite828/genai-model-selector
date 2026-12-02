import copy
import json
import unittest
from evaluation.experiment import cost_scenarios as m


class CostScenarioTests(unittest.TestCase):
    def fixtures(self):
        cases={f'P1-{i:02}':{'id':f'P1-{i:02}','task':t,'prompt':'Ficticio'} for i,t in enumerate(m.TASKS,1)}
        generators={s:{'digest':'test-'+s} for s in ('A','B')};events=[]
        for key in cases:
            for slot in generators:
                ident=key+'-'+slot
                events+=[{'event':'started','assignment_id':ident},{'event':'result','assignment_id':ident,'case_id':key,'generator_slot':slot,
                          'result':{'status':'completed','outcome_unknown':False,'truncated':False,'protocol_integrity_ok':True,'verified_digest':'test-'+slot,
                                    'wall_seconds':2 if slot=='A' else 3,'provider_metrics':{'prompt_eval_count':11,'eval_count':13},'response':'SYNTHETIC_ANSWER_SENTINEL'}}]
        return cases,events,generators

    def test_arithmetic_has_explicit_units_and_does_not_call_capital_marginal(self):
        r=m.economic_cost(3600,watts=100,hardware_eur=1000,lifetime_hours=1000,tariff=.22)
        self.assertAlmostEqual(r['scenario_energy_kwh'],.1);self.assertAlmostEqual(r['scenario_electricity_eur'],.022)
        self.assertAlmostEqual(r['scenario_amortization_eur'],1);self.assertAlmostEqual(r['scenario_complete_eur'],1.022)

    def test_preprocessing_keeps_every_original_and_uses_router_budget_surrogate(self):
        cases,events,generators=self.fixtures();rows=m.preprocess(cases,events,generators)
        self.assertEqual(len(rows),10);self.assertEqual(rows[0]['planning_tokens'],514)
        self.assertEqual(rows[0]['native_output_tokens'],13)
        self.assertNotIn('SYNTHETIC_ANSWER_SENTINEL',json.dumps(rows));self.assertIsNone(rows[0]['measured_complete_eur'])

    def test_changed_duplicate_unresolved_or_invalid_data_cannot_be_filtered_away(self):
        for kind in ('digest','duration','token','outcome','duplicate','unresolved'):
            cases,events,generators=self.fixtures();r=events[1]['result']
            if kind=='digest':r['verified_digest']='changed'
            if kind=='duration':r['wall_seconds']=float('nan')
            if kind=='token':r['provider_metrics']['eval_count']=True
            if kind=='outcome':r['outcome_unknown']=True
            if kind=='duplicate':events.append(copy.deepcopy(events[1]))
            if kind=='unresolved':events.pop()
            with self.assertRaises(ValueError):m.preprocess(cases,events,generators)

    def test_nine_scenarios_preserve_unknown_measured_cost_and_closed_gates(self):
        cases,events,generators=self.fixtures();rows=m.preprocess(cases,events,generators)
        policy=json.loads(m.POLICY.read_text());r,baseline=m.build(rows,policy,{'hardware_eur':1400,'electricity_eur_kwh':.15})
        self.assertEqual(len(r['scenarios']),9);self.assertEqual(len(baseline),10)
        self.assertIsNone(r['measured_complete_eur']);self.assertFalse(r['complete_cost_profiles_accepted']);self.assertFalse(r['P2_P3_released'])
        center=next(s for s in r['scenarios'] if s['central']);self.assertAlmostEqual(center['models']['B']['scenario_complete_eur_sum']/center['models']['A']['scenario_complete_eur_sum'],1.5)

    def test_no_unknown_economic_input_is_treated_as_zero(self):
        for field in ('hardware_eur','lifetime_hours','tariff','watts'):
            args={'hardware_eur':1000,'lifetime_hours':1000,'tariff':.2,'watts':20};args[field]=None
            with self.assertRaises(ValueError):m.economic_cost(1,**args)

    def test_scenario_policy_cannot_grant_empirical_acceptance(self):
        p=json.loads(m.POLICY.read_text());p['empirical_catalogue_activation_allowed']=True
        with self.assertRaises(ValueError):m.validate_policy(p)
