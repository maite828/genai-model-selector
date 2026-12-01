import copy
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from evaluation.experiment import quality_ledger as ledger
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

    def test_relative_cli_paths_export_bound_receipts_without_regrading(self):
        cases,originals,rows=self.material()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();prepared=root/'data/experiment/p1_prepared';prepared.mkdir(parents=True)
            (prepared/'p1.cases.json').write_text(json.dumps({'cases':[dict(id=k,**v) for k,v in cases.items()]}))
            (prepared/'capture-journal.jsonl').write_text(''.join(json.dumps(dict(assignment_id=k,**v))+'\n' for k,v in originals.items()))
            open_folder=root/'data/mistral/open';open_folder.mkdir(parents=True)
            open_rows=[r for r in rows if r['task'] in ('knowledge','summary','writing')]
            (open_folder/'grades.json').write_text(json.dumps(open_rows))
            for kind in ('code','reasoning'):
                folder=root/f'data/experiment/p1_{kind}_quality';folder.mkdir(parents=True)
                (folder/'grades.json').write_text(json.dumps([r for r in rows if r['task']==kind]))
            exporter=root/'exporter.py';exporter.write_text('Synthetic exporter identity')
            with patch.object(ledger,'ROOT',root),patch.object(ledger,'__file__',str(exporter)),patch('evaluation.experiment.mistral_quality.report',return_value=({'control_summary':{'passed':True},'completed':True},open_rows)) as report:
                out=ledger.export(os.path.relpath(root/'output'),os.path.relpath(open_folder))
            report.assert_called_once_with(open_folder.resolve())
            self.assertEqual(out['accounted'],200);self.assertTrue((root/'output/result.json').exists())
            self.assertIn('data/mistral/open/grades.json',out['source_sha256'])


if __name__=='__main__':unittest.main()
