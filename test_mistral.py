import copy
from decimal import Decimal
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from external import Provider,ChatCompletions,ExternalConfig,blockers
from catalogue import CATALOGUE
from execution import InvalidOutput
from mistral_adapter import MistralChatCompletions
import mistral_setup as setup
from router import RouteRequest


def provider():
    return Provider.model_validate(json.loads((Path(__file__).parent/'config/mistral.example.json').read_text())['providers'][0])


def reply():
    return {'id':'response-unit-test','model':'mistral-large-4-0','choices':[{'finish_reason':'stop','message':{'content':[
        {'type':'thinking','thinking':[{'type':'text','text':'Internal synthetic reasoning, not the answer'}]},
        {'type':'text','text':'{"estado":'}, {'type':'text','text':'"LISTO"}'}]}}],
        'usage':{'prompt_tokens':18,'completion_tokens':40,'completion_tokens_details':{'reasoning_tokens':30},
                 'prompt_tokens_details':{'cached_tokens':4}}}


class MistralAdapterTests(unittest.TestCase):
    def test_requested_model_low_4096_and_json_without_groq_specific_argument(self):
        p=provider();r=RouteRequest(prompt='Fictional control',privacy='public',allow_remote=True,
                                   output_tokens=4096,expected_format='json')
        body=MistralChatCompletions().payload(p,r)
        self.assertEqual((body['model'],body['reasoning_effort'],body['max_tokens']),('mistral-large-4-0','low',4096))
        self.assertNotIn('include_reasoning',body);self.assertEqual(body['response_format'],{'type':'json_object'})

    def test_only_final_text_returned_full_completion_kept_without_double_counting(self):
        data=reply();before=copy.deepcopy(data);g=MistralChatCompletions().parse(data,'json')
        self.assertEqual(g.text,'{"estado":"LISTO"}')
        self.assertEqual((g.input_tokens,g.output_tokens,g.reasoning_tokens,g.answer_tokens),(18,40,30,10))
        self.assertEqual(g.cached_input_tokens,4);self.assertEqual(g.answer_tokens_basis,'completion_minus_reasoning')
        self.assertEqual(g.provider_response_id,'response-unit-test')
        self.assertEqual(data,before)

    def test_missing_breakdown_stays_unknown_and_direct_variant_supported(self):
        data=reply();data['usage']={'prompt_tokens':18,'completion_tokens':40}
        g=MistralChatCompletions().parse(data,'json')
        self.assertIsNone(g.reasoning_tokens);self.assertIsNone(g.answer_tokens)
        data['usage']['reasoning_tokens']=12
        self.assertEqual(MistralChatCompletions().parse(data,'json').answer_tokens,28)

    def test_inconsistent_boolean_or_negative_usage_is_rejected(self):
        for value in (True,-1,41):
            data=reply();data['usage']['completion_tokens_details']['reasoning_tokens']=value
            with self.assertRaises(InvalidOutput):MistralChatCompletions().parse(data,'json')
        data=reply();data['usage']['reasoning_tokens']=29
        with self.assertRaises(InvalidOutput):MistralChatCompletions().parse(data,'json')

    def test_no_final_text_truncation_tools_or_unknown_chunks_are_rejected(self):
        data=reply();data['choices'][0]['message']['content']=data['choices'][0]['message']['content'][:1]
        with self.assertRaises(InvalidOutput):MistralChatCompletions().parse(data,'text')
        for change in ('length','tool','unknown'):
            data=reply()
            if change=='length':data['choices'][0]['finish_reason']='length'
            elif change=='tool':data['choices'][0]['message']['tool_calls']=[{'function':{}}]
            else:data['choices'][0]['message']['content'].append({'type':'unexpected'})
            with self.assertRaises(InvalidOutput):MistralChatCompletions().parse(data,'json')

    def test_public_template_cannot_spend_and_free_allowlist_is_not_extended(self):
        c=ExternalConfig.model_validate_json((Path(__file__).parent/'config/mistral.example.json').read_text())
        with patch.dict(os.environ,{'MISTRAL_API_KEY':'unit-test-placeholder'}):
            reasons=blockers(c,CATALOGUE,c.providers[0],connection_test=True)
            self.assertIn('external_disabled',reasons);self.assertIn('api_budget_zero',reasons)
            free=c.model_copy(update={'mode':'free_only'})
            self.assertIn('free_destination_not_allowlisted',blockers(free,CATALOGUE,free.providers[0],connection_test=True))


class MistralPrivateSetupTests(unittest.TestCase):
    def test_private_key_permissions_and_symlink_are_checked(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'mistral.key'
            with patch.object(setup,'KEY_PATH',p):
                self.assertIsNone(setup.read_key())
                setup.private_write(p,'unit-test-placeholder\n');self.assertEqual(p.stat().st_mode&0o777,0o600)
                self.assertEqual(setup.read_key(),'unit-test-placeholder')
                p.chmod(0o644)
                with self.assertRaises(ValueError):setup.read_key()

    def test_configuration_preserves_existing_cap_and_explicit_removal_preserves_period(self):
        with tempfile.TemporaryDirectory() as d,patch.object(setup,'CONFIG_PATH',Path(d)/'mistral.json'):
            c=setup.configure();self.assertEqual(c.budget_eur,Decimal(0))
            c=c.model_copy(update={'budget_eur':Decimal(5)})
            setup.private_write(setup.CONFIG_PATH,c.model_dump_json())
            self.assertEqual(setup.configure(),c)
            unlimited=setup.remove_project_limit();self.assertIsNone(unlimited.budget_eur)
            self.assertEqual(unlimited.budget_period,c.budget_period)
            self.assertEqual(unlimited.providers,c.providers)
            self.assertEqual(setup.configure(),unlimited)
            invalid=c.model_copy(update={'budget_period':'other-period'})
            setup.private_write(setup.CONFIG_PATH,invalid.model_dump_json())
            with self.assertRaises(ValueError):setup.remove_project_limit()

    def test_thinking_redaction_preserves_usage_and_original(self):
        data=reply();safe=setup.redact_thinking(data)
        self.assertEqual(safe['usage'],data['usage'])
        self.assertNotIn('thinking',safe['choices'][0]['message']['content'][0])
        self.assertIn('thinking',data['choices'][0]['message']['content'][0])


if __name__=='__main__':unittest.main()
