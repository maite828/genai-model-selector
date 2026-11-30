import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from evaluation.experiment import summarize as s


class SummaryChecks(unittest.TestCase):
    def test_numeric_reference_tolerance_does_not_accept_booleans_or_relative_error(self):
        self.assertFalse(s.value_match(True, 1))
        self.assertFalse(s.value_match(1, True))
        self.assertTrue(s.value_match(1.0000000005, 1))
        self.assertFalse(s.value_match(1e9+1, 1e9))
        self.assertFalse(s.value_match(float('inf'), 5))
        self.assertFalse(s.value_match(10**400, 5))
        self.assertFalse(s.value_match([True], [1]))

    def test_completeness_and_value_matching_are_kept_separate(self):
        c = s.reference_check('{"a":9,"b":2,"extra":0}', {'a':1,'b':2})
        self.assertEqual(c['coverage_level'], 3)
        self.assertFalse(c['all_reference_values_match'])
        self.assertFalse(c['exact_keys'])
        self.assertEqual(c['matching_reference_fields'], ['b'])
        c = s.reference_check('{"dia":"Martes"}', {'dia':'martes'})
        self.assertFalse(c['all_reference_values_match'])
        self.assertIn('semantically equivalent', c['scope'])

    def test_invalid_objects_cannot_match_and_unknown_is_not_zero(self):
        for text in ('{"a":1,"a":1}', '{"a":NaN}', '```json\n{"a":1}\n```'):
            self.assertFalse(s.reference_check(text, {'a':1})['all_reference_values_match'])
        self.assertEqual(s.distribution([]), {'n':0,'minimum':None,'median':None,'maximum':None,'sum':None})

    def setup_journal(self, folder, events):
        protocol = s.cfg.load_protocol()
        rows = [{'assignment_id':'P1-X01-A','case_id':'P1-X01','generator_slot':'A',
                 'expected_model_digest':protocol['generators'][0]['digest']}]
        (folder/'manifest.json').write_text('{}')
        (folder/'capture-start.json').write_text(json.dumps({
            'prepared_manifest_sha256':s.cfg.sha(folder/'manifest.json'),
            'environment':{'capture_sha256':s.cfg.sha(s.capture.__file__)}}))
        (folder/'p1.cases.json').write_text(json.dumps({'cases':[{
            'id':'P1-X01','task':'reasoning','semantic_group':'fixture',
            'expected_json':{'a':1},'provenance':{'previous_development_exposure':False}}]}))
        (folder/'capture-journal.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in events))
        return protocol, rows, {}

    def test_unresolved_attempt_remains_visible_and_duplicate_attempt_is_rejected(self):
        event = {'event':'started','assignment_id':'P1-X01-A',
                 'expected_digest':s.cfg.load_protocol()['generators'][0]['digest']}
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);prepared=self.setup_journal(folder,[event])
            with patch.object(s.capture,'load_prepared',return_value=prepared):
                _,rows,unresolved,_=s.evidence_rows(folder)
                self.assertEqual(rows,[]);self.assertEqual(unresolved,{'P1-X01-A'})
            self.setup_journal(folder,[event,event])
            with patch.object(s.capture,'load_prepared',return_value=prepared):
                with self.assertRaises(ValueError):s.evidence_rows(folder)

    def test_loading_memory_and_failed_assignments_have_explicit_denominators(self):
        row={'status':'invalid','reason':'truncated','has_text':True,'truncated':True,
             'outcome_unknown':False,'protocol_integrity_ok':True,'wall_seconds':4,
             'provider_metrics':{'load_duration':2_000_000_000},'reference_check':None,
             'resources_before':{'memory_total_bytes':16,'memory_available_bytes':None,
                                 'process_peak_rss_bytes':5},
             'resources_after':{'memory_total_bytes':16,'memory_available_bytes':None,
                                'process_peak_rss_bytes':6}}
        result=s.aggregate([row],2)
        self.assertEqual(result['not_attempted_or_unresolved'],1)
        self.assertEqual(result['truncated'],1)
        self.assertEqual(result['provider_load_seconds']['median'],2)
        self.assertIsNone(result['memory']['available_bytes']['minimum'])
        self.assertEqual(result['json_reference_checks']['with_text_and_integrity'],0)


if __name__=='__main__':unittest.main()
