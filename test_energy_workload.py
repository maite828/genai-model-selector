import unittest
from evaluation.energy.workload import run_block,assess_coverage,MAX_CALLS


class WorkloadTests(unittest.IsolatedAsyncioTestCase):
    async def run_fake(self,seconds, *, status=200,uncertain=False):
        self.elapsed=0;self.calls=0;self.phase={'executions':[]}
        async def execute(result,request,bindings,url,policy):
            self.assertEqual(request.privacy,'internal');self.assertFalse(request.allow_remote)
            self.assertEqual(request.output_tokens,1024);self.assertEqual(policy.max_models,1)
            self.assertLessEqual(policy.total_timeout_seconds,90-self.elapsed)
            self.elapsed+=seconds;self.calls+=1
            result['execution']={'status':'completed' if status==200 else 'failed','outcome_unknown':uncertain}
            return 'synthetic output',status
        await run_block('local-small','synthetic','cost',self.phase,lambda:None,executor=execute,clock=lambda:self.elapsed)

    async def test_blocks_are_sustained_without_inserting_idle_sleep(self):
        await self.run_fake(8)
        self.assertEqual(self.calls,3)
        self.assertEqual(self.elapsed,24)
        self.assertTrue(self.phase['duration_target_met'])

    async def test_fast_runs_are_bounded_and_never_claim_duration_target(self):
        await self.run_fake(1)
        self.assertEqual(self.calls,MAX_CALLS)
        self.assertFalse(self.phase['duration_target_met'])

    async def test_long_runs_stop_after_minimum_calls(self):
        await self.run_fake(35)
        self.assertEqual(self.calls,2)
        self.assertLessEqual(self.elapsed,90)

    async def test_failed_and_uncertain_runs_do_not_launch_more_calls(self):
        await self.run_fake(2,status=503)
        self.assertEqual(self.calls,1)
        with self.assertRaises(RuntimeError):await self.run_fake(2,status=504,uncertain=True)
        self.assertEqual(self.calls,1)

    async def test_coverage_acceptance_requires_all_preregistered_operational_conditions(self):
        await self.run_fake(8)
        self.phase['energy_window']={'coverage_fraction':.85,'samples':18}
        self.assertTrue(assess_coverage(self.phase)['accepted'])
        self.phase['energy_window']['coverage_fraction']=.79
        self.assertFalse(assess_coverage(self.phase)['accepted'])
        self.phase['energy_window']={'coverage_fraction':.9,'samples':0}
        self.assertFalse(assess_coverage(self.phase)['accepted'])

    async def test_reanalysis_uses_recorded_thresholds(self):
        await self.run_fake(8)
        self.phase['energy_window']={'coverage_fraction':.85,'samples':18}
        self.assertFalse(assess_coverage(self.phase,{'minimum_coverage':.9})['accepted'])
        self.assertFalse(assess_coverage(self.phase,{'minimum_block_seconds':30})['accepted'])
        with self.assertRaises(ValueError):assess_coverage(self.phase,{'minimum_coverage':0})
