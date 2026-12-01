import copy
import unittest
from evaluation.experiment import p1_transport_recovery as m

def failure():return {'status':502,'response':None,'outcome_unknown':False,'integrity_ok':False,'execution':{'outcome_unknown':False,'reason':'provider_http_error','http_status':520}}

class RecoveryTests(unittest.TestCase):
    def test_only_terminal_no_content_520_is_recoverable(self):
        value=failure();self.assertTrue(m.known_terminal_520(value))
        for field,new in [('response','already received'),('outcome_unknown',True),('status',200)]:
            v=copy.deepcopy(value);v[field]=new;self.assertFalse(m.known_terminal_520(v))
        for field,new in [('http_status',429),('reason','timeout'),('outcome_unknown',True)]:
            v=copy.deepcopy(value);v['execution'][field]=new;self.assertFalse(m.known_terminal_520(v))
    def test_parent_failure_is_retained_and_requires_explicit_recovery_mode(self):
        events=[{'event':'started','blind_id':'X'},{'event':'result','blind_id':'X','result':failure()}]
        self.assertEqual(m.records(events,{'X'},allow_parent_error=True)['X'],failure())
        with self.assertRaises(ValueError):m.records(events,{'X'})
    def test_duplicate_unresolved_or_unknown_attempts_never_replay(self):
        start={'event':'started','blind_id':'X'};end={'event':'result','blind_id':'X','result':failure()}
        for events in [[start],[start,start],[start,end,end]]:
            with self.assertRaises(ValueError):m.records(events,{'X'},allow_parent_error=True)
        end['result']['outcome_unknown']=True
        with self.assertRaises(ValueError):m.records([start,end],{'X'},allow_parent_error=True)
