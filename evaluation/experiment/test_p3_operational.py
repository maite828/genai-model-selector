import copy
from contextlib import nullcontext
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from evaluation.experiment import p3_operational as op,p3_policy


class OperationalTests(unittest.TestCase):
 def setUp(self):
  self.policy={'frozen_rules':{'main_profile':{'quality':.5,'cost':.5,'emissions':0},'minimum_reference_quality':.6,'request_budget_eur':.02},'diagnostic':{'summary':{'enabled_for_P3':True}},'normalization':{'summary':{'quality':{'min':.7,'max':.9},'cost':{'min':0,'max':.01}}}}
  self.cat={'models':[{'id':'a','location':'local','quality':{'summary':.7},'eur_per_1k':.001},{'id':'b','location':'local','quality':{'summary':.9},'eur_per_1k':.01}]}
  request={'prompt':'Texto ficticio','task':'summary','privacy':'public'}
  d=p3_policy.select(**request,policy=self.policy,catalogue=self.cat)
  self.row={'assignment_id':'fiction-OP-WSM','case_id':'fiction','strategy':'WSM','request':request,'expected_decision':d,'selected_id':'b','payload':{'model':'fiction'},'expected_model_digest':'d'}
  self.result={'status':'completed','response':'Salida ficticia','outcome_unknown':False,'protocol_integrity_ok':True,'wall_seconds':.1,'format_valid':True,'truncated':False,'Q_IA':None}
 def test_no_release_blocks_before_graph_or_model(self):
  with tempfile.TemporaryDirectory() as d,patch.object(op,'graph') as graph:
   r=op.run(root=Path(d));self.assertEqual(r['new_records'],0);self.assertEqual(r['status'],'blocked');graph.assert_not_called()
 def test_invalid_limit_is_read_only(self):
  with patch.object(op,'inspect') as inspect:
   for n in (0,11,True):
    with self.assertRaises(ValueError):op.run(limit=n)
   inspect.assert_not_called()
 def test_abstention_never_probes_or_generates(self):
  self.policy['diagnostic']['summary']['enabled_for_P3']=False
  self.row['expected_decision']=p3_policy.select(**self.row['request'],policy=self.policy,catalogue=self.cat);self.row['selected_id']=None
  with patch.object(op.cfg,'observe') as observe,patch.object(op.capture,'generate') as generate:
   r=op.graph(self.policy,self.cat,{}).invoke({'row':self.row})['result']
   self.assertEqual(r['status'],'abstained');self.assertFalse(r['generator_attempted']);self.assertIsNone(r['energy_joules']);observe.assert_not_called();generate.assert_not_called()
 def test_dispatch_once_without_quality_copy_and_metadata_on_both_sides(self):
  with patch.object(op.cfg,'observe',return_value={'ollama_version':'fiction'}) as observe,patch.object(op.capture,'generate',return_value=copy.deepcopy(self.result)) as generate:
   r=op.graph(self.policy,self.cat,{}).invoke({'row':self.row})['result']
   self.assertEqual(r['response'],'Salida ficticia');self.assertTrue(r['generator_attempted']);self.assertIsNone(r['Q_IA']);self.assertEqual(observe.call_count,2);generate.assert_called_once()
 def test_decision_drift_blocks_before_provider(self):
  self.row['expected_decision']={}
  with patch.object(op.capture,'generate') as generate:
   with self.assertRaises(ValueError):op.graph(self.policy,self.cat,{}).invoke({'row':self.row})
   generate.assert_not_called()
 def test_selector_receives_only_request_and_frozen_profiles(self):
  with patch.object(op.p3_policy,'select',wraps=p3_policy.select) as select,patch.object(op.cfg,'observe',return_value={'ollama_version':'fiction'}),patch.object(op.capture,'generate',return_value=copy.deepcopy(self.result)):
   op.graph(self.policy,self.cat,{}).invoke({'row':self.row})
   self.assertEqual(set(select.call_args.kwargs),{'prompt','task','privacy','policy','catalogue'})
 def test_pre_dispatch_metadata_failure_invokes_no_generator(self):
  with patch.object(op.cfg,'observe',side_effect=ValueError('drift')),patch.object(op.capture,'generate') as generate:
   r=op.graph(self.policy,self.cat,{}).invoke({'row':self.row})['result']
   self.assertEqual(r['status'],'blocked');self.assertFalse(r['protocol_integrity_ok']);self.assertFalse(r['generator_attempted']);generate.assert_not_called()
 def test_post_dispatch_metadata_drift_is_not_successful_integrity(self):
  with patch.object(op.cfg,'observe',side_effect=[{'ollama_version':'fiction'},ValueError('drift')]),patch.object(op.capture,'generate',return_value=copy.deepcopy(self.result)):
   r=op.graph(self.policy,self.cat,{}).invoke({'row':self.row})['result']
   self.assertFalse(r['protocol_integrity_ok']);self.assertTrue(r['generator_attempted'])
 def test_uncertain_generation_stays_unknown(self):
  self.result.update(status='uncertain',outcome_unknown=True)
  with patch.object(op.cfg,'observe',return_value={'ollama_version':'fiction'}),patch.object(op.capture,'generate',return_value=copy.deepcopy(self.result)):
   r=op.graph(self.policy,self.cat,{}).invoke({'row':self.row})['result']
   self.assertTrue(r['outcome_unknown']);self.assertEqual(r['status'],'uncertain')
 def test_durable_journal_resumes_only_never_attempted_records(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);folder=root/op.FOLDER;folder.mkdir(parents=True);(root/'data/experiment').mkdir(exist_ok=True,parents=True)
   rows=[{**self.row,'assignment_id':str(i)} for i in range(2)]
   with patch.object(op,'inspect',return_value={'ready':True}),patch.object(op,'load',return_value=({},self.policy,self.cat,{},rows)),patch.object(op.capture,'capture_lock',return_value=nullcontext()),patch.object(op.cfg,'observe',return_value={'ollama_version':'fiction'}),patch.object(op.capture,'generate',side_effect=lambda *a,**kw:copy.deepcopy(self.result)) as generate:
    self.assertEqual(op.run(limit=1,root=root)['remaining'],1);self.assertEqual(op.run(limit=1,root=root)['remaining'],0);self.assertEqual(op.run(root=root)['new_records'],0);self.assertEqual(generate.call_count,2)
   events=op.capture.read_lines(folder/'capture-journal.jsonl');self.assertEqual(len(events),4)
 def test_interrupted_journal_never_replays(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);folder=root/op.FOLDER;folder.mkdir(parents=True)
   op.capture.append(folder/'capture-journal.jsonl',{'event':'started','assignment_id':self.row['assignment_id']})
   with patch.object(op,'inspect',return_value={'ready':True}),patch.object(op,'load',return_value=({},self.policy,self.cat,{},[self.row])),patch.object(op.capture,'capture_lock',return_value=nullcontext()),patch.object(op.capture,'generate') as generate:
    with self.assertRaises(ValueError):op.run(root=root)
    generate.assert_not_called()
 def test_incomplete_export_does_not_create_result(self):
  with tempfile.TemporaryDirectory() as d,patch.object(op,'report',return_value={'complete':False}):
   with self.assertRaises(ValueError):op.export(root=Path(d))
   self.assertFalse((Path(d)/op.PUBLIC_RESULT).exists())
