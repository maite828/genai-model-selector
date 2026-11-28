import unittest
from evaluation.improvement.five_family import summary
from evaluation.improvement.five_family_checks import same,program_source

class FrozenDevelopmentChecks(unittest.TestCase):
 def test_reference_rejects_boolean_counts_and_extra_keys(self):
  self.assertFalse(same({'count':True},{'count':1}))
  self.assertFalse(same({'count':1,'extra':0},{'count':1}))
  self.assertTrue(same({'count':1.0},{'count':1}))
  self.assertFalse(same({'flag':1},{'flag':True}))
 def test_failed_analysis_does_not_disappear_from_denominator(self):
  a={'case_id':'dev','task':'reasoning','model':'local','policy':'staged-1024'}
  r={**a,'stage':'analysis','status':'invalid','done_reason':'length','latency_ms':2,'output_tokens':1024}
  out=summary({'assignments':[a]},[r])
  self.assertEqual(out['policies']['staged-1024']['planned'],1)
  self.assertEqual(out['policies']['staged-1024']['final_completed'],0)
  self.assertEqual(out['policies']['staged-1024']['analysis_truncated'],1)
  self.assertEqual(out['groups'][0]['quality_validation'],'no_final_response')
 def test_unsupported_sources_are_rejected_without_execution(self):
  for code in ['import os\ndef f(values):\n return values',
               'def f(values):\n return __import__("os").getcwd()',
               'def f(values):\n return values.__class__',
               '@print\ndef f(values):\n return values',
               'def f(values=print("unexpected")):\n return values']:
   with self.subTest(source=code),self.assertRaises(ValueError):program_source(code,'f')
 def test_stateful_set_method_is_checked_not_mistaken_for_unsupported_source(self):
  code='def f(values):\n seen=set()\n result=[]\n for value in values:\n  if value not in seen:\n   seen.add(value)\n   result.append(value)\n return result'
  self.assertEqual(program_source(code,'f'),code)
if __name__=='__main__':unittest.main()
