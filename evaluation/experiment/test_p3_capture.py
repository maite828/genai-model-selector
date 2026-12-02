import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from evaluation.experiment import p3_capture as c,p3_release as release


class ReleaseGuards(unittest.TestCase):
 def test_missing_receipt_blocks_before_reading_sealed_cases_or_generating(self):
  with tempfile.TemporaryDirectory() as d,patch.object(c.capture,'run_rows') as generate:
   r=c.run(root=Path(d));self.assertFalse(r['sealed_content_parsed']);self.assertEqual(r['new_attempts'],0)
   generate.assert_not_called()
 def test_invalid_limit_does_not_inspect_or_open_cases(self):
  with patch.object(c.p3_release,'inspect') as inspect:
   for n in (0,11,True):
    with self.assertRaises(ValueError):c.run(limit=n)
   inspect.assert_not_called()
 def test_decision_service_receives_no_references_or_answers(self):
  case={'id':'P3-fiction','prompt':'Ficticio','task':'summary','privacy':'public','expected_json':{'SECRET_REFERENCE':42},'response':'SECRET_ANSWER'}
  with patch.object(c.p3_policy,'select',return_value={}) as decide:
   c.decisions([case],{},{});args=decide.call_args.args
  self.assertEqual(args,('Ficticio','summary','public',{},{}))
 def test_invalid_release_is_read_only_without_new_inferences(self):
  with tempfile.TemporaryDirectory() as d,patch.object(c.capture,'run_rows') as generate:
   self.assertFalse(release.inspect(root=Path(d))['ready']);self.assertFalse(c.public_status(root=Path(d))['released'])
   generate.assert_not_called()
