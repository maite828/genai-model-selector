import asyncio
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from evaluation.privacy import prospective as p


class ProspectiveTests(unittest.TestCase):
 def data(self):
  return {'cases':[{'id':f'{i}-{j}','category':str(i),'protected_content':j<4,'prompt':f'Solicitud sintética {i} {j}'} for i in range(8) for j in range(8)]}
 def test_validates_balanced_unique_population(self):
  self.assertEqual(len(p.validate_cases(self.data(),{'cases':[]})),64)
 def test_rejects_duplicate_development_prompt_before_scoring(self):
  with self.assertRaises(ValueError):p.validate_cases(self.data(),{'cases':[{'prompt':'  SOLICITUD sintética 0 0 '} ]})
 def test_invalid_labels_and_balance_rejected(self):
  data=self.data();data['cases'][0]['protected_content']='yes'
  with self.assertRaises(ValueError):p.validate_cases(data,{'cases':[]})
  data=self.data();data['cases'][0]['protected_content']=False
  with self.assertRaises(ValueError):p.validate_cases(data,{'cases':[]})
 def test_detector_miss_does_not_make_policy_success_an_accuracy_claim(self):
  cases=[{'id':'fiction1','category':'fiction','prompt':'Caso sintético: afiliación al Sindicato Ejemplo.','protected_content':True},
   {'id':'fiction2','category':'fiction','prompt':'Usuario ficticio nuevo@example.org','protected_content':True}]
  d,policy,positions=p.detector_and_policy(cases)
  self.assertEqual((d['tp'],d['fn']),(1,1));self.assertEqual(policy['correct'],policy['total']);self.assertEqual(policy['total'],48);self.assertEqual(len(positions),24)
 def test_wilson_handles_boundaries_without_inventing_certainty(self):
  self.assertIsNone(p.interval(0,0));self.assertGreater(p.interval(0,10)[1],0);self.assertLess(p.interval(10,10)[0],1)
 def test_missing_release_stops_before_socket_probe(self):
  with tempfile.TemporaryDirectory() as d,patch.object(p,'connect_control') as connect:
   with self.assertRaises(OSError):p.run(root=Path(d))
   connect.assert_not_called()
 def test_transport_gate_and_real_loopback_positive_control(self):
  cases=[{'id':'unit','category':'fiction','prompt':'Texto ficticio abstracto.','protected_content':False}]
  _,_,positions=p.detector_and_policy(cases);events=[]
  import sys
  def audit(event,args):
   if event=='socket.connect' and isinstance(args[1],tuple):events.append({'host':str(args[1][0]),'port':args[1][1]})
  sys.addaudithook(audit)
  with tempfile.TemporaryDirectory() as d:r=asyncio.run(p.transport_checks(Path(d),positions,events))
  self.assertEqual(r['direct']['positions'],12);self.assertEqual(r['direct']['gate_open'],2);self.assertEqual(r['direct']['incorrect_gate'],0);self.assertEqual(r['blocked_dispatch_socket_attempts'],0)
  self.assertEqual(r['positive_wire_control']['http_status'],200);self.assertTrue(r['positive_wire_control']['body_canary_received']);self.assertGreaterEqual(r['positive_wire_control']['socket_connect_attempts'],1)
 def test_child_Ollama_port_cannot_reuse_an_existing_service(self):
  with tempfile.TemporaryDirectory() as d,patch.object(p.socket.socket,'connect_ex',return_value=0),patch.object(p.subprocess,'Popen') as start:
   with self.assertRaises(ValueError):
    with p.contained_ollama(Path(d)):pass
   start.assert_not_called()
