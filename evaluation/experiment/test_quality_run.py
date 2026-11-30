import asyncio
import json
import unittest
from unittest.mock import patch
from evaluation.experiment import quality_run as g


class SmallQualityProtocolTests(unittest.TestCase):
    def test_experimental_ceiling_does_not_change_application_or_zero_cost_constraints(self):
        provider={'id':'groq-free','candidate_id':'remote','endpoint':'https://api.groq.com/openai/v1/chat/completions',
            'model':'openai/gpt-oss-120b','key_env':'GROQ_API_KEY','input_token_ceiling':24000,'output_token_ceiling':4096}
        self.assertEqual(g.JudgeProvider.model_validate(provider).output_token_ceiling,4096)
        with self.assertRaises(ValueError):g.base.Provider.model_validate({**provider,'output_token_ceiling':4097})
        self.assertEqual(g.JudgeRequest(prompt='test').output_tokens,4096)
        with self.assertRaises(ValueError):g.JudgeRequest(prompt='test',max_cost=1)
        with self.assertRaises(ValueError):g.JudgeRequest(prompt='test',privacy='internal')

    def test_partial_snapshot_does_not_turn_not_executed_into_zero(self):
        mapping=[{'blind_id':'one'},{'blind_id':'two'}]
        rows=g.quality_rows(mapping,{'one':{'Q_IA':.8,'scores':{},'eligibility_issues':[]}})
        self.assertEqual(rows[0]['Q_IA'],.8)
        self.assertFalse(rows[1]['attempted']);self.assertIsNone(rows[1]['Q_IA'])
        self.assertEqual(rows[1]['eligibility_issues'],['not_executed'])

    def test_failed_regression_blocks_credentials_and_generation(self):
        with patch.object(g.base,'load',return_value={}),patch.object(g,'control_result',return_value={'passed':False}), \
             patch.object(g.base,'read_key') as key,patch.object(g.base,'execute_provider') as execute:
            with self.assertRaisesRegex(ValueError,'failed'):asyncio.run(g.run('unused','P1'))
            key.assert_not_called();execute.assert_not_called()


if __name__=='__main__':unittest.main()
