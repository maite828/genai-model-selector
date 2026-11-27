import unittest
from code_checks import source
from review_assist import score


class ReviewTests(unittest.TestCase):
    def test_weighted_score_keeps_exact_fraction_and_partial_format_credit(self):
        result=score({'correction':2,'clarity':3,'anchors':[1,1,0],'format_checks':[1,0],'evidence':'Observed fixture failure.'})
        self.assertEqual(result['instrucciones_0_3'],2)
        self.assertEqual((result['Q_numerador'],result['Q_denominador']),(42,60))

    def test_invalid_scores_or_missing_evidence_cannot_be_exported(self):
        for change in ({'correction':4},{'anchors':[1,1]},{'format_checks':[1,2]},{'evidence':''}):
            annotation={'correction':3,'clarity':3,'anchors':[1,1,1],'format_checks':[1,1],'evidence':'Evidence'}
            annotation.update(change)
            with self.assertRaises(ValueError):score(annotation)

    def test_unsafe_source_is_rejected_without_execution(self):
        for text in ('import os\ndef f(x):\n return x','@danger()\ndef f(x):\n return x',
                     'def f(x):\n return x.__class__','def f(x):\n return open("file")'):
            with self.assertRaises(ValueError):source(text,'f')


if __name__=='__main__':unittest.main()
