import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from evaluation.calibration.status import audit

class QualityProgressTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.p=Path(self.tmp.name);(self.p/'snapshot_material').mkdir()
        case={'id':'P1-K01','task':'knowledge','expected_json':{'answer':1}}
        record={'response_id':'test-response','case_id':'P1-K01','model_id':'local-small','status':'completed','response':'{"answer":1}'}
        plan={k:record[k] for k in ['response_id','case_id','model_id']}
        for name,data in [('snapshot_material/cases.json',{'cases':[case]}),('RESTRINGIDO_execution_plan.json',[plan])]:
            (self.p/name).write_text(json.dumps(data))
        (self.p/'requests.jsonl').write_text('{}\n')
        (self.p/'RESTRINGIDO_responses.jsonl').write_text(json.dumps(record)+'\n')
        hashes={name:hashlib.sha256((self.p/name).read_bytes()).hexdigest() for name in ['snapshot_material/cases.json','RESTRINGIDO_execution_plan.json','requests.jsonl']}
        (self.p/'capture_manifest.json').write_text(json.dumps({'input_sha256':hashes,'latest_review_snapshot':'snapshot'}))
        for who in ['Maite','Arturo']:
            for base in [self.p,self.p/'snapshot']:
                d=base/('evaluacion_'+who);d.mkdir(parents=True)
                with (d/'puntuaciones.csv').open('w',newline='') as f:
                    writer=csv.writer(f);writer.writerow(['correccion_0_3','cobertura_0_3','instrucciones_0_3','claridad_0_3']);writer.writerow(['','','',''])

    def test_objective_counts_never_fill_missing_human_quality(self):
        report=audit(self.p)
        self.assertEqual(report['cells'][0]['reference_matches'],1)
        self.assertIsNone(report['cells'][0]['human_quality'])
        self.assertTrue(all(r['rows_with_all_scores']==0 for r in report['human_sheets']))
        self.assertFalse(report['code']['historical_results_rechecked_without_execution'])
        self.assertFalse(report['catalogue_updated']);self.assertEqual(report['network_calls'],0)

    def test_tampered_material_and_duplicate_response_are_rejected(self):
        responses=self.p/'RESTRINGIDO_responses.jsonl';before=responses.read_text()
        responses.write_text(before+before)
        with self.assertRaises(ValueError):audit(self.p)
        responses.write_text(before);(self.p/'requests.jsonl').write_text('changed')
        with self.assertRaises(ValueError):audit(self.p)
