import unittest
from evaluation.selection.checks import source
from evaluation.selection.compare_local import summarize

class SelectionChecks(unittest.TestCase):
 def test_safe_annotation_source_is_returned_unchanged(self):
  text='def prefix_sums(values: list[int]) -> list[int]:\n return values.copy()'
  self.assertEqual(source(text,'prefix_sums'),text)
 def test_unsafe_annotations_imports_and_wrong_signatures_are_rejected(self):
  for text in ['def prefix_sums(values: open("x")):\n return []',
   'def prefix_sums(values):\n return __import__("os").getcwd()',
   'import os\ndef prefix_sums(values):\n return []',
   'def prefix_sums(values=[]):\n return values']:
   with self.subTest(text=text),self.assertRaises(ValueError):source(text,'prefix_sums')
 def test_warmups_do_not_count_as_measured_quality_results(self):
  p={'model_order':['local']};r={'model':'local','stage':'warmup','status':'completed','latency_ms':1,'output_tokens':10}
  s=summarize(p,[r]);self.assertEqual(s['local_inference_attempts'],1)
  self.assertEqual(s['attempted_results'],0);self.assertEqual(s['models']['local']['planned'],10)
  self.assertEqual(s['models']['local']['warmups_recorded'],1)
 def test_failed_and_truncated_attempts_are_kept_in_denominators(self):
  p={'model_order':['local']};r={'model':'local','stage':'final','status':'invalid','done_reason':'length','latency_ms':1,'output_tokens':512}
  s=summarize(p,[r]);self.assertEqual(s['attempted_results'],1)
  self.assertEqual(s['models']['local']['completed'],0);self.assertEqual(s['models']['local']['truncated'],1)
  self.assertEqual(s['models']['local']['output_tokens_observed'],512);self.assertEqual(s['models']['local']['planned'],10)
