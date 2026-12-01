"""Evaluation agents cannot release sealed material or bypass controls and budget."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient

import app
from agent_workflow import CoordinatorPolicy
import evaluation_agent as e


def call(name,**args):return {'function':{'name':name,'arguments':args or {'scope':'current'}}}
def reply(*calls):return {'done':True,'done_reason':'stop','message':{'role':'assistant','content':'private internal rationale','tool_calls':list(calls)}}


class EvidenceGateTests(unittest.TestCase):
 def test_materials_hashed_without_parsing_sealed_content(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);snap=root/'snap';snap.mkdir();(root/'evaluation/evidence').mkdir(parents=True)
   (snap/'p3.cases.json').write_text('SEALED_NOT_EVEN_VALID_JSON')
   commitment={'file_sha256':{'p3.cases.json':e.sha(snap/'p3.cases.json')},'counts':{'P1':100,'P2':25,'P3':75},'semantic_independence_validated':False}
   for p in [snap/'commitment.json',root/'evaluation/evidence/partitions-commitment.json']:p.write_text(json.dumps(commitment))
   result=e.verify_materials(snap,root);self.assertTrue(result['verified']);self.assertFalse(result['P2_P3_content_parsed'])
   (snap/'p3.cases.json').write_text('CHANGED')
   with self.assertRaises(ValueError):e.verify_materials(snap,root)

 def test_missing_quality_and_synthetic_catalogue_never_approve_final_evaluation(self):
  r=e.readiness_report({'verify_materials':{'verified':True},'summarize_p1':{'all_assignments_have_results':True},'check_quality':{'v3_controls_passed':False,'v3_coverage_complete':False}})
  self.assertEqual(r['status'],'blocked');self.assertIn('quality_controls_not_passed',r['blockers']);self.assertIn('empirical_catalogue_not_activated',r['blockers']);self.assertFalse(r['P2_P3_released'])

 def test_quality_component_progress_requires_bound_sources_and_annotations(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);folder=root/'data/experiment/p1_code_quality';folder.mkdir(parents=True)
   (root/'source.txt').write_text('Pinned source')
   (folder/'annotations.json').write_text('[]')
   plan={'source_sha256':{'source.txt':e.sha(root/'source.txt')}}
   (folder/'plan.json').write_text(json.dumps(plan))
   report={'version':'p1-code-four-axis-v1','plan_sha256':e.sha(folder/'plan.json'),
           'annotations_sha256':e.sha(folder/'annotations.json'),'summary':{'planned':40,'rated':39,'unrated':1}}
   (folder/'result.json').write_text(json.dumps(report))
   self.assertEqual(e.component_state(root)['code']['rated'],39)
   self.assertEqual(e.component_state(root)['reasoning']['rated'],0)
   (root/'source.txt').write_text('Changed source')
   with self.assertRaises(ValueError):e.component_state(root)


class EvaluationAgentTests(unittest.IsolatedAsyncioTestCase):
 def transport(self,replies,cloud=False):
  queue=iter(replies)
  def handle(request):
   self.assertEqual(request.url.host,'127.0.0.1')
   if request.url.path=='/api/tags':data={'models':[{'name':'qwen2.5:latest','digest':'synthetic-digest',**({'remote_host':'example.invalid'} if cloud else {})}]}
   elif request.url.path=='/api/show':data={'capabilities':['completion','tools']}
   else:data=next(queue)
   return httpx.Response(200,json=data)
  return httpx.MockTransport(handle)

 async def run_case(self,replies,*,paid=False,cloud=False):
  with tempfile.TemporaryDirectory() as d,patch.object(e,'verify_materials',return_value={'verified':True}),patch.object(e,'p1_summary',return_value={'all_assignments_have_results':True,'quality_consolidated':False,'new_generator_calls':0,'summary':{'results':200}}),patch.object(e,'quality_state',return_value={'v3_controls_passed':False,'v3_coverage_complete':False}),patch.object(e,'assess_quality',new=AsyncMock(return_value={'controls':{'passed':False},'P1_started':False})) as paid_tool:
   result=await e.run_evaluation(e.EvaluationRequest(allow_paid_quality=paid),transport=self.transport(replies,cloud),output_root=d)
   files=list(Path(d).glob('*/report.json'));self.assertEqual(len(files),1)
   return result,paid_tool

 async def test_agent_selects_audit_tools_and_reports_real_blockers(self):
  r,paid=await self.run_case([reply(call('inspect_state'),call('verify_materials'),call('summarize_p1'),call('check_quality')),
      reply(call('assess_readiness'),call('finish_report'))])
  self.assertEqual(r['status'],'blocked');paid.assert_not_awaited();self.assertNotIn('private internal rationale',json.dumps(r));self.assertEqual(r['P2_P3_model_calls'],0)

 async def test_no_paid_phase_without_explicit_budget_authorization(self):
  r,paid=await self.run_case([reply(call('verify_materials'),call('summarize_p1'),call('check_quality'),call('assess_open_answers'))])
  self.assertEqual(r['reason'],'paid_quality_not_authorized');paid.assert_not_awaited()

 async def test_paid_control_failure_never_becomes_quality_success(self):
  r,paid=await self.run_case([reply(call('verify_materials'),call('summarize_p1'),call('check_quality'),call('assess_open_answers')),
      reply(call('check_quality'),call('assess_readiness'),call('finish_report'))],paid=True)
  self.assertEqual(paid.await_count,1);self.assertEqual(r['status'],'blocked');self.assertFalse(r['checks']['assess_open_answers']['P1_started'])

 async def test_unknown_tools_extra_args_and_premature_report_fail_closed(self):
  for item in [call('read_p3'),call('verify_materials',scope='current',path='secret'),call('finish_report')]:
   r,paid=await self.run_case([reply(item)]);self.assertEqual(r['status'],'failed');paid.assert_not_awaited()

 async def test_remote_backed_coordinator_is_rejected(self):
  r,paid=await self.run_case([],cloud=True);self.assertEqual(r['reason'],'installed_local_evaluation_agent_required');paid.assert_not_awaited()

 async def test_failed_controls_stop_before_grading_without_pooling(self):
  with tempfile.TemporaryDirectory() as d:
   folder=Path(d);(folder/'plan.json').write_text('{}');(folder/'controls-result.json').write_text('{}')
   with patch.object(e.mistral_quality,'load',return_value={}),patch.object(e.mistral_quality,'gate',return_value={'passed':False}),patch.object(e.mistral_quality,'run',new=AsyncMock()) as run:
    r=await e.assess_quality(folder)
   self.assertFalse(r['P1_started']);run.assert_not_awaited()


class EvaluationApiTests(unittest.TestCase):
 def test_session_and_idempotency_stop_a_second_evaluation(self):
  payload={'run_id':'83601430-895f-4f66-8bc0-035ed632a58d','allow_paid_quality':False}
  with tempfile.TemporaryDirectory() as d,patch.object(app,'DB_PATH',Path(d)/'db.sqlite'),patch.object(app,'run_evaluation',new=AsyncMock(return_value={'status':'blocked'})) as run:
   c=TestClient(app.app);headers={'X-Session-Token':app.TOKEN}
   self.assertEqual(c.post('/api/evaluation/run',json=payload).status_code,403)
   self.assertEqual(c.post('/api/evaluation/run',json=payload,headers=headers).status_code,200)
   self.assertEqual(c.post('/api/evaluation/run',json=payload,headers=headers).status_code,409);self.assertEqual(run.await_count,1)
   p=c.get('/api/evaluation/progress/'+payload['run_id']).json();self.assertEqual(p['status'],'blocked')

class CompletedAssessmentTests(unittest.IsolatedAsyncioTestCase):
 async def test_completed_frozen_pass_is_read_without_replaying_paid_calls_after_configuration_change(self):
  with tempfile.TemporaryDirectory() as d:
   folder=Path(d);(folder/'plan.json').write_text('{}');(folder/'result.json').write_text('{}')
   report={'completed':True,'control_summary':{'passed':True},'summary':{'rated':103},'api_calls_P1':60,'project_limit_eur':'5'}
   with patch.object(e.mistral_quality,'report',return_value=(report,[])),patch.object(e.mistral_quality,'load') as executable_load,patch.object(e.mistral_quality,'run',new=AsyncMock()) as paid:
    result=await e.assess_quality(folder)
   self.assertEqual(result['new_api_calls'],0);self.assertEqual(result['summary']['rated'],103)
   executable_load.assert_not_called();paid.assert_not_awaited()


class EvaluationSummaryApiTests(unittest.TestCase):
 def test_progress_summary_is_read_only_without_llm_or_paid_api(self):
  state={'components':{'code':{'rated':40,'planned':40,'unrated':0}},'all_original_answers_accounted':200,'full_quality_profile_consolidated':False}
  with patch.object(e,'quality_state',return_value=state),patch.object(e,'run_evaluation',new=AsyncMock()) as agent:
   response=TestClient(app.app).get('/api/evaluation/status')
  self.assertEqual(response.status_code,200);self.assertEqual(response.json()['new_api_calls'],0)
  self.assertEqual(response.json()['components'],state['components']);agent.assert_not_awaited()


class ConsolidatedQualityTests(unittest.IsolatedAsyncioTestCase):
 def test_selected_profile_updates_all_component_counts_and_removes_only_quality_blockers(self):
  with patch('evaluation.experiment.p1_completion.selected',return_value={'source_protocol':'mistral-open-quality-v4-single-v1'}):
   q=e.quality_state()
  self.assertEqual(q['components']['open']['rated'],120);self.assertEqual(q['components']['reasoning']['rated'],40)
  r=e.readiness_report({'verify_materials':{'verified':True},'summarize_p1':{'all_assignments_have_results':True},'check_quality':q})
  self.assertNotIn('quality_controls_not_passed',r['blockers']);self.assertNotIn('open_quality_P1_not_complete',r['blockers'])
  self.assertIn('empirical_catalogue_not_activated',r['blockers']);self.assertIn('defensible_cost_profiles_missing',r['blockers'])
 async def test_complete_selected_profile_never_restarts_a_paid_assessment(self):
  active={'source_protocol':'mistral-open-quality-v4-single-v1','open_control_summary':{'passed':True}}
  with patch('evaluation.experiment.p1_completion.selected',return_value=active),patch.object(e.mistral_quality,'run',new=AsyncMock()) as paid:
   result=await e.assess_quality()
  self.assertEqual(result['new_api_calls'],0);self.assertEqual(result['P1_calls'],120);paid.assert_not_awaited()

class FinalCaptureGuards(unittest.IsolatedAsyncioTestCase):
 async def test_unmet_evidence_stops_before_launching_capture_process(self):
  with patch.object(e.asyncio,'create_subprocess_exec') as launch:
   r=await e.capture_next_phase({})
  self.assertEqual(r['status'],'blocked');self.assertEqual(r['new_attempts'],0);launch.assert_not_called()
 def test_open_answer_completion_does_not_imply_a_complete_five_family_profile(self):
  checks={'verify_materials':{'verified':True},'summarize_p1':{'all_assignments_have_results':True},
          'check_quality':{'v3_controls_passed':True,'v3_coverage_complete':True,'full_quality_profile_consolidated':False}}
  self.assertIn('quality_profile_not_consolidated',e.readiness_report(checks)['blockers'])
