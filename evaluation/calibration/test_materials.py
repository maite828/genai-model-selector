import csv
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('calibration_prepare',HERE/'prepare.py')
prepare=importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)


class MaterialTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((HERE/'cases.json').read_text())
        self.pilot=json.loads((HERE.parent/'pilot/cases.json').read_text())

    def test_balanced_new_public_cases_and_no_difficulty_surrogate(self):
        cases=prepare.validate(self.data,self.pilot)
        self.assertEqual(len(cases),25)
        self.assertTrue(all('difficulty' not in c for c in cases))
        self.assertTrue(all(c['privacy']=='public' for c in cases))

    def test_duplicate_group_or_prompt_and_pilot_reuse_are_rejected(self):
        for field in ('semantic_group','prompt'):
            bad=deepcopy(self.data);bad['cases'][1][field]=bad['cases'][0][field]
            with self.assertRaises(ValueError):prepare.validate(bad,self.pilot)
        bad=deepcopy(self.data);bad['cases'][0]['prompt']=self.pilot['cases'][0]['prompt']
        with self.assertRaises(ValueError):prepare.validate(bad,self.pilot)

    def test_final_split_private_case_and_wrong_family_are_rejected(self):
        bad=deepcopy(self.data);bad['split']='P3_final'
        with self.assertRaises(ValueError):prepare.validate(bad)
        bad=deepcopy(self.data);bad['cases'][0]['privacy']='internal'
        with self.assertRaises(ValueError):prepare.validate(bad)
        bad=deepcopy(self.data);bad['cases'][0]['task']='writing';bad['cases'][-1]['task']='knowledge'
        with self.assertRaises(ValueError):prepare.validate(bad)

    def test_code_reference_outputs_match_trusted_contract_examples(self):
        # Trusted fixture oracles only. Never execute code produced by a model.
        def merge(records):
            keys={k for record in records for k in record}
            return {k:sum(r.get(k,0) for r in records) for k in keys}
        def runs(values):
            result=[]
            for v in values:
                if result and result[-1][0]==v:result[-1][1]+=1
                else:result.append([v,1])
            return result
        oracles={
            'rotate_right':lambda values,k:[values[(i-k)%len(values)] for i in range(len(values))],
            'merge_counts':merge,'compress_runs':runs,
            'intersection_length':lambda pair:max(0,min(p[1] for p in pair)-max(p[0] for p in pair)),
            'chunked':lambda values,size:[values[i:i+size] for i in range(0,len(values),size)]}
        total=0
        for c in self.data['cases']:
            if c['task']!='code':continue
            for fixture in c['code_tests']['fixtures']:
                self.assertEqual(oracles[c['code_tests']['function']](*fixture['args']),fixture['expected'],c['id'])
                total+=1
        self.assertEqual(total,31)

    def test_preparation_does_not_send_answers_or_invent_scores(self):
        with tempfile.TemporaryDirectory() as directory, patch('socket.create_connection') as network:
            out=prepare.prepare(Path(directory)/'prepared')
            network.assert_not_called()
            manifest=json.loads((out/'manifest.json').read_text())
            self.assertEqual(manifest['captured_responses'],0)
            self.assertEqual(manifest['human_ratings_completed'],0)
            self.assertFalse(manifest['final_test_opened'])
            self.assertEqual(manifest['planned_responses'],75)
            requests=[json.loads(s) for s in (out/'requests.jsonl').read_text().splitlines()]
            self.assertEqual(len(requests),25)
            self.assertTrue(all(set(r)=={'case_id','prompt','task','privacy','allow_remote','expected_format','output_tokens'} for r in requests))
            for name,digest in manifest['source_sha256'].items():
                self.assertEqual(prepare.sha(out/'snapshot_material'/name),digest)
            matrix=json.loads((out/'RESTRINGIDO_execution_plan.json').read_text())
            expected_ids={r['response_id'] for r in matrix}
            self.assertEqual(len(expected_ids),75)
            for reviewer in ('Maite','Arturo'):
                with (out/('evaluacion_'+reviewer)/'puntuaciones.csv').open(encoding='utf-8-sig',newline='') as stream:
                    rows=list(csv.DictReader(stream))
                self.assertEqual({r['response_id'] for r in rows},expected_ids)
                self.assertTrue(all(r['estado']=='not_executed' and r['correccion_0_3']=='' for r in rows))
                self.assertTrue(all('model_id' not in r and 'requested_model' not in r for r in rows))


if __name__=='__main__':unittest.main()
