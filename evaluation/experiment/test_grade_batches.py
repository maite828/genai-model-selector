import json
import unittest
from evaluation.experiment import grade_batches as g


class ExperimentalBatchTests(unittest.TestCase):
    def test_batch_limit_does_not_relax_public_only_zero_cost_or_application_limit(self):
        text='x'*22000
        self.assertEqual(g.BatchRequest(prompt=text).max_cost,0)
        with self.assertRaises(ValueError):g.base.RouteRequest(prompt=text)
        for kwargs in ({'privacy':'internal'},{'allow_remote':False},{'max_cost':1}):
            with self.assertRaises(ValueError):g.BatchRequest(prompt='test',**kwargs)

    def test_compaction_preserves_questions_answers_references_and_verified_facts(self):
        row=g.anchors.validation_cases()[0]
        text=g.present([row]);payload=json.loads(text[len(g.anchors.INSTRUCTIONS)+1:])
        case=payload['cases'][0]
        for key in ('prompt','response','reference'):self.assertEqual(case[key],row['packet'][key])
        self.assertEqual(case['preprocessing']['known_format_checks'],row['packet']['preprocessing']['known_format_checks'])
        self.assertEqual(case['preprocessing']['word_count'],row['packet']['preprocessing']['word_count'])


if __name__=='__main__':unittest.main()
