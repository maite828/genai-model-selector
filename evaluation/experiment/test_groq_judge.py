import asyncio
import copy
from decimal import Decimal
import json
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from evaluation.experiment import groq_judge as g


class GroqJudgeTests(unittest.TestCase):
    def rows(self):return g.local.controls()[:2]
    def payload(self, rows):
        return {'rows':[{'id':r['id'],'c':3,'a':'111','f':'11','cl':3,'e':False,'u':False,
                         'why':['Fiel a la fuente','Tres anclajes','Dos requisitos','Texto claro']} for r in rows]}

    def test_public_gate_rejects_missing_or_private_material(self):
        g.public_only([{'privacy':'public','public_synthetic':True}])
        for case in ({},{'privacy':'sensitive','public_synthetic':True},{'privacy':'public','public_synthetic':False}):
            with self.assertRaises(ValueError):g.public_only([case])

    def test_ids_are_matched_explicitly_even_when_order_changes(self):
        rows=self.rows();payload=self.payload(rows);payload['rows'].reverse()
        out=g.parse_batch(json.dumps(payload),rows)
        self.assertEqual(set(out),{r['id'] for r in rows})
        for variant in (payload['rows'][:1],payload['rows']*2,
                        [dict(payload['rows'][0],id='invented'),payload['rows'][1]]):
            with self.assertRaises(ValueError):g.parse_batch(json.dumps({'rows':variant}),rows)

    def test_masks_and_integer_scores_are_strict(self):
        rows=self.rows();payload=self.payload(rows)
        for key,value in [('c',True),('c',4),('a','11'),('a','abc'),('f','111')]:
            bad=copy.deepcopy(payload);bad['rows'][0][key]=value
            with self.assertRaises(ValueError):g.parse_batch(json.dumps(bad),rows)

    def test_uncertainty_and_objective_word_conflict_keep_q_absent(self):
        row=next(r for r in g.local.controls() if r['id']=='W-style')
        payload=self.payload([row]);out=g.parse_batch(json.dumps(payload),[row])[row['id']]
        self.assertIsNone(out['Q_IA']);self.assertIn('word_limit_disagreement',out['eligibility_issues'])
        payload['rows'][0].update(f='10',u=True)
        out=g.parse_batch(json.dumps(payload),[row])[row['id']]
        self.assertIsNone(out['Q_IA']);self.assertIn('judge_uncertain',out['eligibility_issues'])

    def test_paid_or_nonzero_mode_is_blocked_without_financial_side_effect(self):
        g.require_free(SimpleNamespace(mode='free_only',budget_eur=Decimal(0)))
        for mode,budget in [('paid',0),('paid',10),('free_only',1)]:
            with self.assertRaises(ValueError):g.require_free(SimpleNamespace(mode=mode,budget_eur=Decimal(budget)))

    def test_failed_control_gate_prevents_key_and_provider_calls(self):
        provider={'id':'groq-free','candidate_id':'remote','endpoint':'https://api.groq.com/openai/v1/chat/completions',
                  'model':'openai/gpt-oss-120b','key_env':'GROQ_API_KEY','input_token_ceiling':40000,'output_token_ceiling':2048}
        config=SimpleNamespace(mode='free_only',budget_eur=Decimal(0))
        with patch.object(g,'load',return_value={'provider':provider}), \
             patch.object(g,'load_external',return_value=config), \
             patch.object(g,'control_result',return_value={'passed':False}), \
             patch.object(g,'read_key') as key,patch.object(g,'execute_provider') as execute:
            with self.assertRaisesRegex(ValueError,'failed controls'):asyncio.run(g.run('unused','P1'))
            key.assert_not_called();execute.assert_not_called()

    def test_wait_respects_existing_interval_and_exhaustion(self):
        async def no_wait(_):pass
        with patch.object(g,'quota_state',side_effect=[{'remaining':2,'last':100},{'remaining':2,'last':100}]), \
             patch.object(g.time,'time',side_effect=[101,163]),patch.object(g.asyncio,'sleep',side_effect=no_wait) as sleep:
            asyncio.run(g.wait_for_slot(None));sleep.assert_called_once_with(30)
        with patch.object(g,'quota_state',return_value={'remaining':0,'last':None}):
            with self.assertRaisesRegex(ValueError,'exhausted'):asyncio.run(g.wait_for_slot(None))


if __name__=='__main__':unittest.main()
