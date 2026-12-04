"""Synthetic parser faults and real API handlers with loopback-only fixtures, no LLM."""
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import httpx
from fastapi.testclient import TestClient
from catalogue import load_catalogue
from router import route
from evaluation.privacy import packet_transport as probe

def line(pid,source='127.0.0.1.40000',destination='127.0.0.1.11435',name='Python'):
    return f'1700000000.000001 (lo0, proc {name}:{pid}, out) IP {source} > {destination}: tcp 0\n'

class PacketTransportTests(unittest.TestCase):
    def test_positive_roles_and_complete_summary_required(self):
        text=line(10)+line(20,name='ollama')
        result=probe.capture_quality(text,'2 packets captured\n0 packets dropped by kernel\n',{10:'app',20:'ollama'})
        self.assertTrue(result['passed']);self.assertEqual(result['non_loopback'],0)
        self.assertFalse(probe.capture_quality('', '0 packets captured\n0 packets dropped by kernel\n',{10:'app',20:'ollama'})['passed'])
        self.assertFalse(probe.capture_quality(text,'2 packets captured\n',{10:'app',20:'ollama'})['passed'])

    def test_missing_metadata_or_unrecognized_format_cannot_pass(self):
        text=line(10)+line(20,name='ollama')
        for extra in ['1700000000.000001 IP 127.0.0.1.1 > 127.0.0.1.2: tcp 0\n',line(99)]:
            self.assertFalse(probe.capture_quality(text+extra,'3 packets captured\n0 packets dropped by kernel\n',{10:'app',20:'ollama'})['passed'])

    def test_external_endpoint_is_failure_even_with_loopback_positive(self):
        text=line(10)+line(20,name='ollama')+line(10,destination='192.0.2.1.443')
        value=probe.capture_quality(text,'3 packets captured\n0 packets dropped by kernel\n',{10:'app',20:'ollama'})
        self.assertFalse(value['passed']);self.assertEqual(value['non_loopback'],1)

    def test_losses_or_count_mismatch_cannot_pass(self):
        text=line(10)+line(20,name='ollama')
        for summary in ['2 packets captured\n1 packets dropped by kernel\n','3 packets captured\n0 packets dropped by kernel\n']:
            self.assertFalse(probe.capture_quality(text,summary,{10:'app',20:'ollama'})['passed'])

    def test_ipv6_and_effective_owner(self):
        text='1700000000.000001 (lo0, proc :0, eproc Python:10, out) IP6 ::1.40000 > ::1.8766: tcp 0\n'+line(20,name='ollama')
        self.assertTrue(probe.capture_quality(text,'2 packets captured\n0 packets dropped by kernel\n',{10:'app',20:'ollama'})['passed'])

    def test_known_other_ollama_is_separated_unknown_owner_is_not_silently_discarded(self):
        text=line(10)+line(20,name='ollama')+line(30,name='ollama')
        self.assertTrue(probe.capture_quality(text,'3 packets captured\n0 packets dropped by kernel\n',{10:'app',20:'ollama'},{30})['passed'])
        self.assertFalse(probe.capture_quality(text,'3 packets captured\n0 packets dropped by kernel\n',{10:'app',20:'ollama'})['passed'])

    def test_descendants_are_transitive(self):
        rows={1:{'ppid':0},2:{'ppid':1},3:{'ppid':2},4:{'ppid':9}}
        self.assertEqual(probe.descendants(rows,{1}),{1,2,3})

    def test_HTTP_controls_without_generations_or_real_credentials(self):
        import app,direct
        from evaluation.privacy import packet_worker as worker
        names=('DB_PATH','REMOTE_LEDGER','OLLAMA','execute_direct','route','run_workflow')
        originals={name:getattr(app,name) for name in names}
        direct_originals={name:getattr(direct,name) for name in ('OLLAMA','remote_profile')}
        demo=load_catalogue(probe.ROOT/'config/catalogue.demo.json')
        with tempfile.TemporaryDirectory() as d,patch.multiple(app,**originals),patch.multiple(direct,**direct_originals),patch.object(worker,'RECEIVED',[]),patch.object(worker,'RESOLVED',[]),patch.object(worker,'connect_control',return_value={'connected':False,'errno':1}):
            sink=worker.configure(Path(d))
            try:
                app.route=lambda req:route(req,demo)
                with TestClient(app.app) as client:rows=probe.exercise(client,allow_generations=False)
                self.assertEqual(len(rows),12);self.assertTrue(all(r['passed'] for r in rows))
                self.assertEqual(worker.RECEIVED,[probe.PUBLIC_CONTROL,probe.PUBLIC_CONTROL])
                self.assertEqual(worker.RESOLVED,list(probe.PROVIDERS))
            finally:sink.shutdown();sink.server_close()

if __name__=='__main__':unittest.main()
