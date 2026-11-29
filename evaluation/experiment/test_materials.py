import copy
import csv
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('experiment_materials',HERE/'materials.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class DraftBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((HERE/'p1.cases.json').read_text())

    def test_partition_and_exact_development_leakage_are_rejected(self):
        for split in ('P2','P3_final'):
            bad=copy.deepcopy(self.data);bad['split']=split
            with self.assertRaises(ValueError):m.validate(bad)
        with self.assertRaises(ValueError):m.validate(self.data,[self.data['cases'][0]['prompt']])

    def test_duplicates_and_unauthorized_remote_cases_are_rejected(self):
        for field in ('id','prompt','semantic_group'):
            bad=copy.deepcopy(self.data);bad['cases'][1][field]=bad['cases'][0][field]
            with self.assertRaises(ValueError):m.validate(bad)
        bad=copy.deepcopy(self.data);bad['cases'][0]['allow_remote']=True
        with self.assertRaises(ValueError):m.validate(bad)

    def test_export_has_no_answers_no_ratings_no_overwrite_and_no_model_calls(self):
        with tempfile.TemporaryDirectory() as tmp, patch('socket.socket') as network:
            out=Path(tmp)/'packet';manifest=m.prepare(out)
            network.assert_not_called()
            requests=[json.loads(line) for line in (out/'requests.P1.only.jsonl').read_text().splitlines()]
            self.assertEqual(len(requests),100)
            allowed={'case_id','prompt','task','privacy','allow_remote','expected_format','output_tokens'}
            self.assertTrue(all(set(r)==allowed for r in requests))
            for author in ('Maite','Arturo'):
                with (out/f'revision_{author}_VACIA.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
                self.assertEqual(len(rows),200)
                self.assertTrue(all(r['estado']=='not_executed' and r['correccion_0_3']=='' and r['evidencia']=='' for r in rows))
            self.assertEqual(manifest['captured_responses'],0)
            self.assertFalse(manifest['final_test_opened'])
            for name,digest in manifest['artifact_sha256'].items():self.assertEqual(m.sha(out/name),digest)
            with self.assertRaises(FileExistsError):m.prepare(out)

    def test_historical_seed_content_is_preserved_with_exposure_declared(self):
        seed=json.loads((HERE.parent/'calibration/cases.json').read_text())['cases']
        current={c['id']:c for c in self.data['cases']}
        for original in seed:
            actual=current[original['id']]
            for key,value in original.items():
                if key!='allow_remote':self.assertEqual(actual[key],value)
            self.assertTrue(actual['provenance']['previous_development_exposure'])

    def test_new_code_references_against_hand_checked_edge_results(self):
        # Independently tabulated outputs. No execution of generated functions.
        expected={
            'transpose':[[],[],[[1,3],[2,4]],[[7]],[[1],[2],[3]],[[1,2,3]]],
            'balanced':[True,True,True,False,False,False],
            'expand_runs':[[],[2,2,2,1,1],[],[-1,-1],[4,4,4],[3]],
            'clamp_all':[[],[0,0,5],[3],[1,2,3],[-4,-2],[0,0]],
            'differences':[[],[],[3,-2],[0,0],[-3,4],[-4]],
            'in_intervals':[False,True,False,False,True,True],
            'find_first':[-1,0,1,-1,0,0],
            'proper_divisors':[[],[1],[1,2,3],[1,2,3,4,6],[1,3],[1]],
            'flatten_once':[[],[],[1,2,3],[-1,0,2],[7],[4]],
            'is_palindrome':[True,True,True,False,True,True],
            'dot_product':[0,11,0,-11,6,25],
            'split_parity':[[[],[]],[[2,4],[1,3]],[[0,-2],[-1]],[[2,2],[]],[[],[3]],[[0],[5,5]]],
            'longest_positive_run':[0,0,2,3,2,1],
            'ceil_div':[0,1,2,3,100000000000000001,4],
            'sorted_union':[[],[1,2,3],[-2,-1,0],[4],[1,3],[1]]}
        audited=0
        for c in self.data['cases']:
            if c['task']=='code' and not c['provenance']['previous_development_exposure']:
                contract=c['code_tests']
                self.assertEqual([f['expected'] for f in contract['fixtures']],expected[contract['function']],c['id'])
                audited+=len(contract['fixtures'])
        self.assertEqual(audited,90)

if __name__=='__main__':unittest.main()
