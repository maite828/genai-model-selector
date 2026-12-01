import copy
import hashlib
import unittest
from evaluation.experiment.quality_ledger import build
from catalogue import TASKS


class QualityLedgerTests(unittest.TestCase):
    def material(self):
        cases={};originals={};rows=[]
        for task in TASKS:
            for i in range(20):
                key=f'P1-{task}-{i}';group=f'{task}-{i}'
                cases[key]={'task':task,'semantic_group':group,'provenance':{'previous_development_exposure':False}}
                for slot in ('A','B'):
                    ident=key+'-'+slot;response='Synthetic fixture '+ident
                    originals[ident]={'event':'result','case_id':key,'result':{'response':response}}
                    rows.append({'assignment_id':ident,'response_sha256':hashlib.sha256(response.encode()).hexdigest(),
                        'generator_slot':slot,'task':task,'semantic_group':group,'previous_development_exposure':False,
                        'attempted':True,'Q_IA':1.,'verdict':dict(c=3,cov=3,i=3,cl=3,critical_error=False),'eligibility_issues':[]})
        return cases,originals,rows

    def test_complete_records_do_not_invent_cost_or_activate_catalogue(self):
        cases,originals,rows=self.material();out=build(cases,originals,[rows])
        self.assertEqual((out['accounted'],out['rated'],out['unrated']),(200,200,0))
        self.assertFalse(out['catalogue_activated']);self.assertIsNone(out['candidate']['models'][0]['eur_per_1k'])

    def test_recorded_unknown_is_accounted_but_not_averaged_as_zero(self):
        cases,originals,rows=self.material();rows[0].update(Q_IA=None,verdict=None,eligibility_issues=['truncated'])
        out=build(cases,originals,[rows]);cell=out['models']['A']['knowledge']
        self.assertEqual((out['accounted'],out['rated'],out['unrated']),(200,199,1))
        self.assertEqual(cell['Q_IA_mean'],1.)
        self.assertIsNone(out['candidate']['models'][0]['quality']['knowledge'])

    def test_duplicate_rows_and_mismatched_originals_are_rejected(self):
        cases,originals,rows=self.material()
        for bad in [rows[:-1],rows[:-1]+[rows[0]]]:
            with self.assertRaises(ValueError):build(cases,originals,[bad])
        rows[0]['response_sha256']='modified'
        with self.assertRaises(ValueError):build(cases,originals,[rows])

    def test_nonfinite_or_inconsistent_scores_never_enter_a_profile(self):
        cases,originals,rows=self.material()
        for patch in [{'Q_IA':float('nan')},{'Q_IA':.5},{'verdict':dict(c=True,cov=3,i=3,cl=3,critical_error=False)}]:
            bad=copy.deepcopy(rows);bad[0].update(patch)
            with self.assertRaises(ValueError):build(cases,originals,[bad])


if __name__=='__main__':unittest.main()
