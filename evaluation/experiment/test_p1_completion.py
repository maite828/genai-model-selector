import json
from pathlib import Path
import tempfile
import unittest
from evaluation.experiment import p1_completion as m
from catalogue import TASKS

class SelectedQualityTests(unittest.TestCase):
 def create(self,root):
  folder=root/'data/experiment';folder.mkdir(parents=True);(folder/'grades.json').write_text('[]');(folder/'input.json').write_text('{}')
  value={'version':'p1-quality-ledger-v2','source_protocol':m.p1_single_judge.VERSION,'planned':200,'accounted':200,'rated':200,'unrated':0,'all_cells_twenty_rated':True,'models':{s:{t:{'planned':20,'rated':20,'unrated':0} for t in TASKS} for s in ('A','B')},'open_control_summary':{'passed':True,'total':12,'ordinary':9,'eligible_ordinary':9,'c_exact':9,'cov_exact':9,'i_exact':9,'clarity_in_range':9,'central_error_controls_detected':3,'unusable_references_abstained':3},'source_sha256':{'data/experiment/input.json':m.cfg.sha(folder/'input.json')}}
  (folder/'result.json').write_text(json.dumps(value))
  self.selection={'version':'p1-quality-selection-v1','protocol':m.p1_single_judge.VERSION,'report_path':'data/experiment/result.json','report_sha256':m.cfg.sha(folder/'result.json'),'grades_path':'data/experiment/grades.json','grades_sha256':m.cfg.sha(folder/'grades.json')}
  (folder/'quality-selection.json').write_text(json.dumps(self.selection));return folder,value
 def test_no_selection_does_not_promote_legacy_partial_quality(self):
  with tempfile.TemporaryDirectory() as d:self.assertIsNone(m.selected(d))
 def test_selected_receipt_requires_complete_counts_controls_and_unchanged_sources(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);folder,value=self.create(root);self.assertEqual(m.selected(root)['rated'],200)
   (folder/'input.json').write_text('changed')
   with self.assertRaises(ValueError):m.selected(root)
 def test_partial_or_failed_control_receipts_cannot_be_selected_even_if_rehashed(self):
  for field in ('rated','control'):
   with tempfile.TemporaryDirectory() as d:
    root=Path(d);folder,value=self.create(root)
    if field=='rated':value['rated']=199
    else:value['open_control_summary']['i_exact']=8
    (folder/'result.json').write_text(json.dumps(value));self.selection['report_sha256']=m.cfg.sha(folder/'result.json');(folder/'quality-selection.json').write_text(json.dumps(self.selection))
    with self.assertRaises(ValueError):m.selected(root)
 def test_paths_cannot_escape_the_evidence_workspace(self):
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ValueError):m.checked_path(d,'../private.json')
