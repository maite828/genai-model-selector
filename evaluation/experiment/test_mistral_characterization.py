import asyncio
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from evaluation.experiment import mistral_characterization as m
from external import ExternalConfig


class MistralCharacterizationChecks(unittest.TestCase):
    def setUp(self):
        self.cases=[c for c in json.loads((m.PREPARED/'p1.cases.json').read_text())['cases'] if c['task']=='reasoning'] if (m.PREPARED/'p1.cases.json').exists() else [
            {'id':i,'task':'reasoning','privacy':'public','public_synthetic':True,'allow_remote':False,
             'prompt':'Ejercicio ficticio: devuelve JSON con resultado numerico.', 'expected_json':{'n':2},
             'provenance':{'previous_development_exposure':False}} for i in m.CASE_IDS]
        raw=json.loads((m.ROOT/'config/mistral.example.json').read_text())
        raw.update(enabled=True,budget_eur='5')
        self.config=ExternalConfig.model_validate(raw);self.provider=self.config.providers[0]

    def data(self,finish='stop',model='mistral-large-4-0',text='{"n":2}'):
        return {'id':'fixture-response','model':model,'choices':[{'finish_reason':finish,'message':{
            'role':'assistant','content':[{'type':'thinking','thinking':[{'type':'text','text':'private reasoning fixture'}]},
                                         {'type':'text','text':text}]}}],
                'usage':{'prompt_tokens':9,'completion_tokens':12,'completion_tokens_details':{'reasoning_tokens':7}}}

    def test_only_public_twenty_reasoning_cases_and_verbatim_prompts(self):
        rows=m.rows_for(self.cases)
        self.assertEqual([r['case_id'] for r in rows],m.CASE_IDS)
        for c,row in zip(sorted(self.cases,key=lambda c:c['id']),rows):
            self.assertEqual(c['prompt'],row['request']['prompt']);self.assertFalse(c['allow_remote'])
            self.assertTrue(row['request']['allow_remote']);self.assertNotIn('expected_json',row['request'])
            self.assertEqual(row['request']['output_tokens'],4096)
        for change in ({'privacy':'internal'},{'privacy':'sensitive'},{'public_synthetic':False},
                       {'allow_remote':True},{'prompt':'Clave de acceso confidencial para este ejercicio'},{'id':'P3-R01'}):
            bad=deepcopy(self.cases);bad[0].update(change)
            with self.assertRaises(ValueError):m.rows_for(bad)

    def test_private_provider_contract_and_batch_reservation(self):
        m.provider_matches(m.protocol(),self.config,self.provider)
        self.assertEqual(m.reservation(self.provider),Decimal('0.048576'))
        self.assertEqual(20*m.reservation(self.provider),Decimal('0.971520'))
        m.provider_matches(m.protocol(),self.config.model_copy(update={'budget_eur':None}),self.provider)
        m.provider_matches(m.protocol(),self.config.model_copy(update={'budget_eur':Decimal('6')}),self.provider)
        for config,provider in [(self.config.model_copy(update={'budget_period':'other-period'}),self.provider),
                                (self.config,self.provider.model_copy(update={'reasoning_effort':'high'})),
                                (self.config,self.provider.model_copy(update={'endpoint':'https://api.mistral.ai/v1/chat/completions'}))]:
            with self.assertRaises(ValueError):m.provider_matches(m.protocol(),config,provider)

    def test_truncated_response_is_preserved_and_never_scored_as_Q(self):
        row={'expected_json':{'n':2}}
        r=m.outcome(row,502,None,{'reason':'truncated_response','outcome_unknown':False},[m.redact_thinking(self.data(finish='length',text='{"n":'))])
        self.assertEqual(r['response'],'{"n":');self.assertTrue(r['truncated']);self.assertFalse(r['outcome_unknown'])
        self.assertEqual(r['status'],'invalid');self.assertIsNone(r['Q_IA'])
        self.assertFalse(r['reference_check']['json_object_valid'])

    def test_timeout_identity_drift_and_tools_are_not_valid_successes(self):
        row={'expected_json':{'n':2}}
        for data in [None,self.data(model='different-model')]:
            r=m.outcome(row,504,None,{'reason':'timeout','outcome_unknown':True},[data] if data else [])
            self.assertTrue(r['outcome_unknown']);self.assertFalse(r['protocol_integrity_ok'])
        data=self.data();data['choices'][0]['message']['tool_calls']=[{'id':'unexpected'}]
        self.assertIsNone(m.final_text(data))

    def test_unknown_usage_stays_unknown(self):
        r=m.outcome({'expected_json':{'n':2}},200,'{"n":2}',{'attempts':[{}],'latency_ms':10},[self.data()])
        a=m.aggregate([r],20)
        self.assertEqual(a['tokens']['completion']['n'],0);self.assertIsNone(a['tokens']['completion']['sum'])
        self.assertEqual(a['tokens']['breakdown_reported_count'],0);self.assertIsNone(a['Q_IA'])

    def runner_context(self,root,folder,rows):
        from contextlib import ExitStack
        stack=ExitStack()
        stack.enter_context(patch.object(m,'ROOT',root));stack.enter_context(patch.object(m.capture,'ROOT',root))
        stack.enter_context(patch.object(m,'LEDGER',root/'ledger.sqlite'))
        stack.enter_context(patch.object(m,'load',return_value=({'provider':self.provider.model_dump(mode='json')},self.cases,rows)))
        stack.enter_context(patch.object(m,'readiness',return_value=(self.config,self.provider)))
        stack.enter_context(patch.object(m,'reserved_eur',return_value=Decimal('0.048576')))
        stack.enter_context(patch.object(m,'check_models',return_value={'available':True,'http_status':200}))
        stack.enter_context(patch.object(m.asyncio,'sleep',return_value=None))
        return stack

    def test_durable_redacted_reply_precedes_result_and_resume_never_replays(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);folder=root/'run';folder.mkdir();rows=m.rows_for(self.cases)[:2];seen=[]
            async def execute(decision,req,config,provider,ledger,*,capture_payload):
                data=self.data(text='{}');capture_payload(data)
                self.assertTrue((folder/'provider-replies.jsonl').exists())
                self.assertNotIn('private reasoning fixture',(folder/'provider-replies.jsonl').read_text())
                self.assertEqual(len(m.capture.read_lines(folder/'journal.jsonl'))%2,1)
                decision['execution']={'reason':None,'outcome_unknown':False,'attempts':[{}]};seen.append(req.prompt)
                return '{}',200
            with self.runner_context(root,folder,rows),patch.object(m,'execute_provider',side_effect=execute):
                asyncio.run(m.run(folder,limit=1));asyncio.run(m.run(folder,limit=1));again=asyncio.run(m.run(folder))
            self.assertEqual(len(seen),2);self.assertEqual(again['new_attempts'],0)
            self.assertEqual(m.capture.pending(rows,m.capture.read_lines(folder/'journal.jsonl')),[])

    def test_uncertain_call_stops_next_case_and_leaves_global_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);folder=root/'run';folder.mkdir();rows=m.rows_for(self.cases)[:2];calls=[]
            async def execute(decision,*args,**kwargs):
                calls.append(1);decision['execution']={'reason':'timeout','outcome_unknown':True,'attempts':[{}]};return None,504
            with self.runner_context(root,folder,rows),patch.object(m,'execute_provider',side_effect=execute):
                with self.assertRaises(ValueError):asyncio.run(m.run(folder))
                with self.assertRaises(ValueError):asyncio.run(m.run(folder))
            self.assertEqual(len(calls),1);self.assertTrue((root/'data/experiment/active-attempt.json').exists())

    def test_insufficient_remaining_budget_opens_no_transport(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);folder=root/'run';folder.mkdir();rows=m.rows_for(self.cases)
            with (self.runner_context(root,folder,rows),patch.object(m,'reserved_eur',return_value=Decimal('4.5')),
                  patch.object(m,'check_models') as models,patch.object(m,'execute_provider') as execute):
                with self.assertRaises(ValueError):asyncio.run(m.run(folder))
                models.assert_not_called();execute.assert_not_called()

    def test_changed_bound_source_blocks_load_before_any_provider(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);bad=folder/'changed.py';bad.write_text('changed')
            plan={'version':'mistral-reasoning-capture-v1','assignment_count':20,'artifact_sha256':{},'source_sha256':{'changed.py':'0'*64}}
            (folder/'plan.json').write_text(json.dumps(plan))
            with patch.object(m,'ROOT',folder),patch.object(m,'readiness') as provider:
                with self.assertRaises(ValueError):m.load(folder)
                provider.assert_not_called()


if __name__=='__main__':unittest.main()
