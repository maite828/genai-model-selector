import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import httpx

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('experiment_configuration',HERE/'configuration.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class ConfigurationChecks(unittest.TestCase):
    def setUp(self):
        self.protocol=m.load_protocol()

    def metadata(self,mutate=None,paths=None):
        protocol=copy.deepcopy(self.protocol)
        for model in protocol['generators']:
            for key in ('template','system','parameters'):model[key+'_sha256']=hashlib.sha256(b'').hexdigest()
        count={'tags':0}
        def handler(request):
            if paths is not None:paths.append((request.method,request.url.path))
            if request.url.path=='/api/version':return httpx.Response(200,json={'version':protocol['ollama_version']})
            if request.url.path=='/api/tags':
                count['tags']+=1
                rows=[dict(name=p['name'],digest=p['digest'],details={'quantization_level':p['quantization']}) for p in protocol['generators']]
                if mutate:mutate(rows,count['tags'])
                return httpx.Response(200,json={'models':rows})
            if request.url.path=='/api/show':return httpx.Response(200,json={'capabilities':['completion','tools']})
            raise AssertionError('Unexpected API: '+request.url.path)
        return protocol,httpx.MockTransport(handler)

    def test_inspection_calls_metadata_only_and_no_inference(self):
        paths=[];p,t=self.metadata(paths=paths);r=m.observe(p,t)
        self.assertEqual(r['inference_calls'],0)
        self.assertEqual(set(paths),{('GET','/api/version'),('GET','/api/tags'),('POST','/api/show')})

    def test_digest_change_before_or_during_inspection_stops(self):
        for when in (1,2):
            def mutate(rows,count):
                if count==when:rows[0]['digest']='0'*64
            p,t=self.metadata(mutate)
            with self.assertRaises(ValueError):m.observe(p,t)

    def test_remote_backed_entry_is_rejected(self):
        p,t=self.metadata(lambda rows,count:rows[0].update(remote_host='remote.example'))
        with self.assertRaises(ValueError):m.observe(p,t)

    def test_template_and_service_drift_are_rejected(self):
        p,t=self.metadata();p['generators'][0]['template_sha256']='0'*64
        with self.assertRaises(ValueError):m.observe(p,t)
        def wrong_version(request):return httpx.Response(200,json={'version':'different'} if request.url.path=='/api/version' else {'models':[]})
        with self.assertRaises(ValueError):m.observe(self.protocol,httpx.MockTransport(wrong_version))

    def test_assignments_balanced_and_exclude_answers_and_p3(self):
        cases=json.loads((HERE/'p1.cases.json').read_text())['cases'];rows=m.assignments(self.protocol,cases)
        self.assertEqual(len(rows),200)
        self.assertEqual(len({r['assignment_id'] for r in rows}),200)
        self.assertEqual(sum(rows[i]['generator_slot']=='A' for i in range(0,200,2)),50)
        source={c['id']:c for c in cases}
        for r in rows:
            payload=r['payload'];c=source[r['case_id']]
            self.assertEqual(payload['prompt'],c['prompt'])
            self.assertEqual(set(payload),{'model','prompt','stream','keep_alive','options'}|({'format'} if 'expected_json' in c else set()))
            self.assertEqual(r['status'],'not_executed')
        cases=copy.deepcopy(cases);cases[0]['id']='P3-K01'
        with self.assertRaises(ValueError):m.assignments(self.protocol,cases)

    def test_preparation_hashes_final_material_without_loading_or_exporting_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'repo';here=root/'evaluation/experiment';here.mkdir(parents=True)
            evidence=root/'evaluation/evidence';evidence.mkdir()
            snapshot=Path(tmp)/'snapshot';snapshot.mkdir()
            for name in ('p1.cases.json','RUBRIC.md'):(here/name).write_bytes((HERE/name).read_bytes())
            (snapshot/'p1.cases.json').write_bytes((HERE/'p1.cases.json').read_bytes())
            # Deliberately not JSON. Preparation must hash P3, never parse it.
            (snapshot/'p3.cases.json').write_text('FINAL MATERIAL NOT TO BE PARSED')
            commitment={'file_sha256':{p.name:m.sha(p) for p in snapshot.iterdir()}}
            (snapshot/'commitment.json').write_text(json.dumps(commitment))
            public=evidence/'partitions-commitment.json';public.write_text(json.dumps(commitment))
            config=copy.deepcopy(self.protocol)
            config['material_sha256']={'p1.cases.json':m.sha(here/'p1.cases.json'),'RUBRIC.md':m.sha(here/'RUBRIC.md'),'partitions-commitment.json':m.sha(public)}
            config_path=Path(tmp)/'local-protocol.v1.json';config_path.write_text(json.dumps(config))
            out=Path(tmp)/'prepared'
            with patch.object(m,'ROOT',root),patch.object(m,'HERE',here),patch('socket.socket') as network:
                record=m.prepare(out,config_path=config_path,snapshot=snapshot)
                network.assert_not_called()
                self.assertFalse(record['formal_execution_allowed'])
                self.assertEqual(record['assignment_count'],200)
                self.assertFalse((out/'p3.cases.json').exists())
                with self.assertRaises(FileExistsError):m.prepare(out,config_path=config_path,snapshot=snapshot)
                (snapshot/'p3.cases.json').write_text('TAMPERED')
                with self.assertRaises(ValueError):m.prepare(Path(tmp)/'must_not_exist',config_path=config_path,snapshot=snapshot)
                self.assertFalse((Path(tmp)/'must_not_exist').exists())

    def test_endpoint_and_generation_changes_are_rejected(self):
        for mutate in (lambda p:p.update(endpoint='https://remote.example'),lambda p:p['generation']['options'].update(num_predict=2048),lambda p:p.update(allowed_splits=['P3'])):
            p=copy.deepcopy(self.protocol);mutate(p)
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/'changed.json';path.write_text(json.dumps(p))
                with self.assertRaises(ValueError):m.load_protocol(path)

if __name__=='__main__':unittest.main()
