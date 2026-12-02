import copy
import unittest
from evaluation.experiment.configuration import load_protocol
from evaluation.experiment.phase_capture import phase_assignments
from evaluation.experiment.p2_report import summarize


class P2CaptureAuditTests(unittest.TestCase):
 def setUp(self):
  self.protocol=load_protocol();self.protocol['allowed_splits']=['P2']
  self.cases=[{'id':f'P2-{task}-{i}','task':task,'prompt':'Fictional request','privacy':'public','allow_remote':False}
    for task in ('knowledge','reasoning','code','summary','writing') for i in range(5)]
  self.rows=phase_assignments(self.protocol,self.cases,'P2')

 def events(self,n):
  events=[]
  for row in self.rows[:n]:
   events.extend([{'event':'started','assignment_id':row['assignment_id']},{'event':'result',
    'assignment_id':row['assignment_id'],'case_id':row['case_id'],'generator_slot':row['generator_slot'],
    'result':{'status':'completed','response':'Example','outcome_unknown':False,'protocol_integrity_ok':True,
       'verified_digest':row['expected_model_digest'],'wall_seconds':1,'format_valid':True,'truncated':False,
       'energy_joules':None,'emissions_gco2e':None,'complete_cost_eur':None,'Q_IA':None}}])
  return events

 def test_partial_and_complete_counts_do_not_imply_quality(self):
  for n in (10,50):
   r=summarize(self.cases,self.events(n),self.protocol)
   self.assertEqual((r['attempted'],r['remaining'],r['quality_scored']),(n,50-n,0))
   self.assertEqual(r['quality_pending'],n)

 def test_truncation_retained_without_replacement_or_quality_zero(self):
  events=self.events(50);events[1]['result'].update(status='invalid',truncated=True)
  r=summarize(self.cases,events,self.protocol)
  self.assertEqual((r['attempted'],r['completed'],r['truncated'],r['remaining']),(50,49,1,0))
  self.assertEqual(r['quality_scored'],0)

 def test_changed_identity_or_fabricated_measurement_rejected(self):
  for field,value in [('verified_digest','bad'),('complete_cost_eur',0),('Q_IA',1),('wall_seconds',float('nan'))]:
   events=self.events(10);events[1]['result'][field]=value
   with self.assertRaises(ValueError):summarize(self.cases,events,self.protocol)

 def test_duplicates_and_interrupted_attempts_not_ignored(self):
  events=self.events(10)
  for change in (events+[copy.deepcopy(events[-1])],events[:-1]):
   with self.assertRaises(ValueError):summarize(self.cases,change,self.protocol)

 def test_public_status_checks_sources_and_never_exposes_text(self):
  import json,tempfile
  from pathlib import Path
  from evaluation.experiment.phase_capture import digest
  from evaluation.experiment.p2_report import public_status
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);evidence=root/'evaluation/evidence/p2-capture.json';evidence.parent.mkdir(parents=True)
   sources={'journal_sha256':'data/experiment/post-P1/P2/capture-journal.jsonl',
      'plan_sha256':'data/experiment/post-P1/P2/plan.json','freeze_sha256':'data/experiment/final-freeze.json'}
   hashes={}
   for key,name in sources.items():
    p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('private source');hashes[key]=digest(p)
   summary={'version':'P2-technical-capture-v1','planned':50,'attempted':50,'completed':50,'truncated':0,
      'quality_scored':0,'quality_pending':50,'response':'PRIVATE_RESPONSE',**hashes}
   evidence.write_text(json.dumps(summary))
   status=public_status(root=root)
   self.assertEqual(status['completed'],50);self.assertNotIn('PRIVATE_RESPONSE',json.dumps(status))
   (root/sources['journal_sha256']).write_text('changed')
   self.assertIsNone(public_status(root=root))
