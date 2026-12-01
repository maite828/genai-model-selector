import copy
import unittest
from evaluation.experiment.open_quality_profile import build


class OpenQualityProfileTests(unittest.TestCase):
    def material(self):
        rows=[]
        for slot in ('A','B'):
            for task in ('knowledge','summary','writing'):
                for i in range(20):
                    key=f'{slot}-{task}-{i}'
                    rows.append({'assignment_id':key,'blind_id':key,'generator_slot':slot,'task':task,
                        'semantic_group':f'{task}-{i}','previous_development_exposure':i<5,
                        'attempted':True,'Q_IA':1.,'verdict':dict(c=3,cov=3,i=3,cl=3,critical_error=False),
                        'eligibility_issues':[]})
        return {'control_summary':{'passed':True},'completed':True,'api_calls_P1':60,'version':'synthetic-test'},rows

    def test_complete_component_preserves_missing_families_and_costs(self):
        summary,rows=self.material();out=build(summary,rows)
        self.assertTrue(out['open_family_coverage_complete']);self.assertFalse(out['all_five_families_consolidated'])
        for model in out['candidate']['models']:
            self.assertEqual(model['quality']['writing'],1.)
            self.assertIsNone(model['quality']['reasoning']);self.assertIsNone(model['quality']['code'])
            self.assertIsNone(model['eur_per_1k']);self.assertIsNone(model['g_per_1k'])
        self.assertFalse(out['catalogue_activated'])

    def test_missing_rating_retains_denominator_and_does_not_activate_partial_mean(self):
        summary,rows=self.material();rows[0].update(Q_IA=None,verdict=None,eligibility_issues=['truncated'])
        out=build(summary,rows);part=out['models']['A']['knowledge']
        self.assertEqual((part['planned'],part['attempted'],part['rated'],part['unrated']),(20,20,19,1))
        self.assertEqual(part['Q_IA_mean'],1.);self.assertIsNone(out['candidate']['models'][0]['quality']['knowledge'])
        self.assertFalse(out['open_family_coverage_complete'])

    def test_failed_controls_incomplete_batches_and_duplicate_ids_rejected(self):
        summary,rows=self.material()
        for patch in [{'control_summary':{'passed':False}},{'completed':False},{'api_calls_P1':59}]:
            with self.assertRaises(ValueError):build({**summary,**patch},rows)
        rows[-1]['assignment_id']=rows[0]['assignment_id']
        with self.assertRaises(ValueError):build(summary,rows)

    def test_changed_weights_nonfinite_scores_and_wrong_family_counts_rejected(self):
        summary,rows=self.material()
        for patch in [{'Q_IA':.5},{'Q_IA':float('nan')},{'eligibility_issues':['unverified']},
                      {'task':'code'},{'verdict':dict(c=True,cov=3,i=3,cl=3,critical_error=False)}]:
            bad=copy.deepcopy(rows);bad[0].update(patch)
            with self.assertRaises(ValueError):build(summary,bad)


if __name__=='__main__':unittest.main()
