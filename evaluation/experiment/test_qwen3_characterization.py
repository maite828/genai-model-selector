from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import httpx
from evaluation.experiment import qwen3_characterization as m


class Qwen3CandidateChecks(unittest.TestCase):
    def setUp(self):
        self.row={'assignment_id':'P1-R01-Q3','case_id':'P1-R01','expected':{'n':2},'payload':m.payload('Devuelve JSON con n igual a dos.')}
        self.protocol=m.pin()

    def transport(self,raw=None,timeout=False,remote=False):
        def handle(req):
            self.assertEqual(req.url.host,'127.0.0.1')
            if req.url.path=='/api/chat':
                sent=json.loads(req.content);self.assertEqual(sent['model'],'qwen3:8b');self.assertTrue(sent['think'])
                if timeout:raise httpx.ReadTimeout('synthetic timeout')
                return httpx.Response(200,json=raw if raw is not None else {'model':m.MODEL,'message':{'role':'assistant','content':'{"n":2}',
                    'thinking':'never persist this reasoning fixture'},'done':True,'done_reason':'stop','eval_count':50,'total_duration':1000})
            if req.url.path=='/api/ps':return httpx.Response(200,json={'models':[{'name':m.MODEL,'size':7000000000,'size_vram':7000000000,'context_length':8192}]})
            if req.url.path=='/api/version':return httpx.Response(200,json={'version':'0.30.10'})
            if req.url.path=='/api/tags':return httpx.Response(200,json={'models':[{'name':m.MODEL,'digest':'a'*64,'size':5000000000,'details':{'quantization_level':'Q4_K_M'},**({'remote_host':'example.com'} if remote else {})}]})
            if req.url.path=='/api/show':return httpx.Response(200,json={'capabilities':['completion','thinking'],'template':'fixture','system':'','parameters':''})
            self.fail('Unexpected endpoint '+req.url.path)
        return httpx.MockTransport(handle)

    def test_metadata_is_local_and_rejects_remote_backing_or_drift(self):
        observed=m.metadata(self.transport())
        self.assertEqual(observed['digest'],'a'*64)
        m.observe(observed,self.transport())
        bad=deepcopy(observed);bad['digest']='b'*64
        with self.assertRaises(ValueError):m.observe(bad,self.transport())
        with self.assertRaises(ValueError):m.metadata(self.transport(remote=True))

    def test_original_prompts_unchanged_and_restricted_cases_rejected(self):
        cases=[{'id':i,'task':'reasoning','prompt':'Ejercicio ficticio '+i,'expected_json':{'n':2},
                'privacy':'public','public_synthetic':True,'allow_remote':False} for i in m.CASE_IDS]
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);file=p/'p1.cases.json';file.write_text(json.dumps({'cases':cases}))
            with patch.object(m,'PREPARED',p),patch.object(m.capture,'load_prepared'):
                c,rows=m.cases_and_rows()
                self.assertEqual(rows[0]['payload']['messages'][0]['content'],cases[0]['prompt'])
                self.assertNotIn('expected',rows[0]['payload']);self.assertEqual(len(rows),20)
                for mutation in ({'id':'P2-R01'},{'privacy':'sensitive'},{'public_synthetic':False},{'allow_remote':True}):
                    bad=deepcopy(cases);bad[0].update(mutation);file.write_text(json.dumps({'cases':bad}))
                    with self.assertRaises(ValueError):m.cases_and_rows()

    def test_reply_is_durable_without_thinking_and_counters_are_not_invented(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);result=m.generate(self.row,self.protocol,folder,self.transport())
            saved=(folder/'provider-replies.jsonl').read_text()
            self.assertNotIn('never persist this reasoning fixture',saved)
            self.assertTrue(json.loads(saved)['payload']['message']['thinking_omitted'])
            self.assertEqual(result['status'],'completed');self.assertTrue(result['reference_check']['all_reference_values_match'])
            self.assertEqual(result['provider_metrics']['eval_count'],50)
            self.assertIsNone(result['reasoning_tokens']);self.assertIsNone(result['answer_tokens']);self.assertIsNone(result['energy_kwh'])

    def test_truncation_and_invalid_json_are_retained_without_retry_or_repair(self):
        with tempfile.TemporaryDirectory() as tmp:
            for i,(text,finish) in enumerate([('{"n":','length'),('not JSON','stop')]):
                folder=Path(tmp)/str(i);folder.mkdir();raw={'model':m.MODEL,'message':{'content':text},'done':True,'done_reason':finish}
                result=m.generate(self.row,self.protocol,folder,self.transport(raw))
                self.assertEqual(result['response'],text);self.assertEqual(result['status'],'invalid')
                self.assertFalse(result['outcome_unknown']);self.assertIsNone(result['Q_IA'])

    def test_unknown_timeout_stops_batch_and_blocks_global_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);folder=root/'run';folder.mkdir()
            with patch.object(m,'ROOT',root),patch.object(m.capture,'ROOT',root),patch.object(m,'observe'):
                with m.capture.capture_lock():
                    with self.assertRaises(ValueError):m.run_rows(folder,self.protocol,[self.row],self.transport(timeout=True))
                self.assertTrue((root/'data/experiment/active-attempt.json').exists())
                with self.assertRaises(ValueError):
                    with m.capture.capture_lock():self.fail('A new capture must be blocked')
                self.assertEqual(len(m.capture.read_lines(folder/'journal.jsonl')),2)

    def test_no_replay_of_completed_assignment_and_preparse_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);folder=root/'run';folder.mkdir()
            with patch.object(m,'ROOT',root),patch.object(m.capture,'ROOT',root),patch.object(m,'observe'):
                with m.capture.capture_lock():self.assertEqual(m.run_rows(folder,self.protocol,[self.row],self.transport()),1)
                with m.capture.capture_lock():self.assertEqual(m.run_rows(folder,self.protocol,[self.row],self.transport()),0)
            self.assertEqual(len(m.capture.read_lines(folder/'provider-replies.jsonl')),1)

    def test_source_change_blocks_loading_before_model_observation(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);(folder/'plan.json').write_text(json.dumps({'version':'qwen3-candidate-capture-v1','source_sha256':{}}))
            with patch.object(m,'metadata') as metadata:
                with self.assertRaises(ValueError):m.load(folder)
                metadata.assert_not_called()

    def test_redaction_is_non_mutating_and_final_json_is_not_rewritten(self):
        raw={'thinking':'private','response':' { "x" : 1 } ','context':[1,2]};safe=m.omit_thinking(raw)
        self.assertEqual(raw['thinking'],'private');self.assertIsNone(safe['thinking'])
        self.assertEqual(safe['response'],raw['response']);self.assertEqual(safe['context'],[1,2])


if __name__=='__main__':unittest.main()
