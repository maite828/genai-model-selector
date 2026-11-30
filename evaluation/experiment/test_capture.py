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
spec=importlib.util.spec_from_file_location('formal_capture',HERE/'capture.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class CaptureChecks(unittest.TestCase):
    def setUp(self):
        self.protocol=m.cfg.load_protocol()
        self.row={'assignment_id':'P1-K01-A','case_id':'P1-K01','generator_slot':'A','expected_model_digest':self.protocol['generators'][0]['digest'],
                  'payload':{'model':'llama3.2:latest','prompt':'fixture','options':self.protocol['generation']['options'],'stream':False,'format':'json'}}

    def transport(self,*,result=None,http_status=200,fail=False):
        def handler(request):
            self.assertEqual(request.url.host,'127.0.0.1');self.assertEqual(request.url.path,'/api/generate')
            if fail:raise httpx.ReadTimeout('synthetic timeout')
            return httpx.Response(http_status,json=result if result is not None else {'model':'llama3.2:latest','done':True,'done_reason':'stop','response':'{"ok":true}','eval_count':4})
        return httpx.MockTransport(handler)

    def test_completion_and_unknown_metrics_are_preserved(self):
        result=m.generate(self.row,self.protocol,self.transport())
        self.assertEqual(result['status'],'completed');self.assertFalse(result['outcome_unknown'])
        self.assertEqual(result['provider_metrics']['eval_count'],4)
        self.assertIsNone(result['energy_joules']);self.assertIsNone(result['Q_IA'])
        self.assertIn('excludes',result['resources_before']['scope'])

    def test_invalid_and_truncated_text_is_not_discarded(self):
        for text,finish in [('not json','stop'),('{"partial":','length')]:
            result=m.generate(self.row,self.protocol,self.transport(result={'model':self.row['payload']['model'],'response':text,'done':True,'done_reason':finish}))
            self.assertEqual(result['response'],text);self.assertEqual(result['status'],'invalid');self.assertFalse(result['outcome_unknown'])
            self.assertEqual(result['truncated'],finish=='length')

    def test_timeout_and_http_failure_stop_with_unknown_outcome(self):
        for transport in (self.transport(fail=True),self.transport(http_status=500)):
            result=m.generate(self.row,self.protocol,transport)
            self.assertTrue(result['outcome_unknown']);self.assertIsNone(result['response'])

    def test_actual_wall_timeout_is_restored_after_exception(self):
        import signal,time
        old=signal.getsignal(signal.SIGALRM)
        with self.assertRaises(TimeoutError):
            with m.wall_timeout(.01):time.sleep(.1)
        self.assertEqual(signal.getsignal(signal.SIGALRM),old)
        self.assertEqual(signal.getitimer(signal.ITIMER_REAL)[0],0)

    def test_json_duplicates_nonfinite_and_wrong_reported_model(self):
        for text in ('{"a":1,"a":2}','{"a":NaN}','{"a":1e999}','[]'):
            self.assertFalse(m.strict_json_object(text))
        r=m.generate(self.row,self.protocol,self.transport(result={'model':'different','response':'{}','done':True,'done_reason':'stop'}))
        self.assertFalse(r['protocol_integrity_ok'])

    def test_journal_does_not_replay_failed_or_invalid_results(self):
        started={'event':'started','assignment_id':self.row['assignment_id']}
        result={'event':'result','assignment_id':self.row['assignment_id'],'result':{'status':'invalid','outcome_unknown':False,'protocol_integrity_ok':True}}
        self.assertEqual(m.pending([self.row],[started,result]),[])
        for events in ([started],[started,result,started],[result]):
            with self.assertRaises(ValueError):m.pending([self.row],events)
        result['result']['outcome_unknown']=True
        with self.assertRaises(ValueError):m.pending([self.row],[started,result])

    def test_durable_global_interruption_marker_blocks_other_runs(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(m,'ROOT',Path(tmp)):
            with m.capture_lock():
                p=Path(tmp)/'data/experiment/active-attempt.json';p.write_text('{}')
            with self.assertRaises(ValueError):
                with m.capture_lock():self.fail('Must not enter capture')

    def test_method_gate_rejects_missing_or_old_human_review_records(self):
        with self.assertRaises(ValueError):m.require_method_record(None,self.protocol)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'obsolete.json';p.write_text(json.dumps({'version':'material-review-record-v1','reviews':[]}))
            with self.assertRaises(ValueError):m.require_method_record(p,self.protocol)

    def test_run_rows_commits_result_and_resumes_only_pending_assignments(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(m,'ROOT',Path(tmp)),patch.object(m.cfg,'observe',return_value={'ollama_version':self.protocol['ollama_version']}):
            folder=Path(tmp)/'run';folder.mkdir()
            other=copy.deepcopy(self.row);other['assignment_id']='P1-K02-A';other['case_id']='P1-K02'
            with m.capture_lock():self.assertEqual(m.run_rows(folder,self.protocol,[self.row],transport=self.transport()),1)
            events=m.read_lines(folder/'capture-journal.jsonl');todo=m.pending([self.row,other],events)
            self.assertEqual([r['assignment_id'] for r in todo],[other['assignment_id']])
            with m.capture_lock():self.assertEqual(m.run_rows(folder,self.protocol,todo,transport=self.transport()),1)
            self.assertEqual(m.pending([self.row,other],m.read_lines(folder/'capture-journal.jsonl')),[])

    def test_timeout_leaves_marker_and_blocks_any_new_capture(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(m,'ROOT',Path(tmp)),patch.object(m.cfg,'observe',return_value={'ollama_version':self.protocol['ollama_version']}):
            folder=Path(tmp)/'run';folder.mkdir()
            with m.capture_lock():m.run_rows(folder,self.protocol,[self.row],transport=self.transport(fail=True))
            self.assertTrue((Path(tmp)/'data/experiment/active-attempt.json').exists())
            with self.assertRaises(ValueError):
                with m.capture_lock():self.fail('Must not continue')

    def test_formal_path_records_technical_method_and_resumes_without_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);folder=root/'prepared';folder.mkdir();(folder/'manifest.json').write_text('{}')
            record=root/'method-fixture.json';record.write_text('{}')
            technical={'file_sha256':m.cfg.sha(record),'provenance':'objective_checks_and_disclosed_AI_review','human_scores_created':0,'method_id':'objective-ai-v1'}
            with patch.object(m,'ROOT',root),patch.object(m,'load_prepared',return_value=(self.protocol,[self.row],{})),patch.object(m,'require_method_record',return_value=technical),patch.object(m,'verify_partition_copy') as verify,patch.object(m.cfg,'observe',return_value={'ollama_version':self.protocol['ollama_version']}),patch.object(m,'environment',return_value={'capture_sha256':m.cfg.sha(m.__file__)}):
                preflight=m.capture(folder,method_record=record,snapshot=root/'snapshot',transport=self.transport())
                self.assertTrue(preflight['formal_execution_allowed']);self.assertEqual(preflight['network_calls'],0)
                result=m.capture(folder,execute=True,method_record=record,snapshot=root/'snapshot',transport=self.transport())
                self.assertEqual(result['new_attempts'],1);verify.assert_called()
                result=m.capture(folder,execute=True,method_record=record,snapshot=root/'snapshot',transport=self.transport())
                self.assertEqual(result['new_attempts'],0)
                self.assertEqual(len(m.read_lines(folder/'capture-journal.jsonl')),2)
                self.assertEqual(json.loads((folder/'capture-start.json').read_text())['evaluation_provenance'],'objective_checks_and_disclosed_AI_review')

    def test_unsupported_preparation_and_p3_assignments_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'manifest.json').write_text(json.dumps({'version':'P3','assignment_count':150}))
            with self.assertRaises(ValueError):m.load_prepared(p)
        with self.assertRaises(ValueError):m.pending([self.row],[{'event':'started','assignment_id':'P3-K01-A'}])

if __name__=='__main__':unittest.main()
