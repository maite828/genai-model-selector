"""Public, bounded sustained workload; separate from thesis quality partitions."""
import hashlib
import time
from execution import ExecutionPolicy,execute_local
from router import RouteRequest,route

PROMPT=('Redacta en español una explicación de entre 250 y 300 palabras para estudiantes '
        'sobre cómo organizar un proyecto de software en equipo. Incluye planificación, '
        'reparto de responsabilidades, pruebas, documentación y revisión de resultados. '
        'Desarrolla cada aspecto con ejemplos concretos. No incluyas datos personales.')
WORKLOAD_VERSION='energy-sustained-writing-v1'
MIN_BLOCK_SECONDS=20
MAX_BLOCK_SECONDS=90
MIN_CALLS=2
MAX_CALLS=6
MIN_COVERAGE=.80
MIN_COVERED_SAMPLES=10


def request_for(profile):
    return RouteRequest(prompt=PROMPT,task='writing',profile=profile,privacy='internal',
                        allow_remote=False,output_tokens=1024)

async def run_block(model_id,model,profile,phase,save, *, executor=None,clock=None):
    executor=executor or execute_local;clock=clock or time.monotonic
    start=clock()
    for repetition in range(MAX_CALLS):
        elapsed=clock()-start
        if repetition>=MIN_CALLS and elapsed>=MIN_BLOCK_SECONDS:break
        remaining=MAX_BLOCK_SECONDS-elapsed
        if remaining<=0:break
        request=request_for(profile);decision=route(request)
        if not decision['selected'] or decision['selected']['id']!=model_id:
            raise RuntimeError('Intended local model not selected')
        policy=ExecutionPolicy(attempt_timeout_seconds=min(40,remaining),
            total_timeout_seconds=min(40,remaining),max_models=1,retries_per_model=0)
        response,status=await executor(decision,request,{model_id:model},'http://127.0.0.1:11434',policy)
        phase['executions'].append({'http_status':status,'execution':decision['execution'],
            'response_sha256':hashlib.sha256((response or '').encode()).hexdigest()})
        save();print(model,'solicitud',repetition+1,'estado',status,flush=True)
        if decision['execution'].get('outcome_unknown'):
            raise RuntimeError('Uncertain inference; no further generation')
        if status!=200:
            phase['generation_failure']=True;break
    phase['observed_monotonic_seconds']=clock()-start
    phase['duration_target_met']=phase['observed_monotonic_seconds']>=MIN_BLOCK_SECONDS
    phase['minimum_calls_met']=len(phase['executions'])>=MIN_CALLS
    save()


def assess_coverage(phase,plan=None):
    plan=plan or {}
    minimum_calls=plan.get("minimum_calls",MIN_CALLS)
    minimum_seconds=plan.get("minimum_block_seconds",MIN_BLOCK_SECONDS)
    coverage=plan.get("minimum_coverage",MIN_COVERAGE)
    samples=plan.get("minimum_covered_samples",MIN_COVERED_SAMPLES)
    if (type(minimum_calls) is not int or minimum_calls<1 or
        type(samples) is not int or samples<1 or
        type(minimum_seconds) not in (int,float) or not 0<minimum_seconds<=90 or
        type(coverage) not in (int,float) or not 0<coverage<=1):
        raise ValueError("Invalid declared capture acceptance thresholds")
    window=phase.get('energy_window') or {}
    executions=phase.get('executions',[])
    conditions={'all_generation_completed':bool(executions) and all(e['http_status']==200 and e['execution']['status']=='completed' for e in executions),
                'minimum_calls_met':len(executions)>=minimum_calls,
                'minimum_block_duration_met':phase.get('observed_monotonic_seconds',0)>=minimum_seconds,
                'minimum_coverage_met':window.get('coverage_fraction',0)>=coverage,
                'minimum_sample_count_met':window.get('samples',0)>=samples}
    return {'accepted':all(conditions.values()),'conditions':conditions,
            'thresholds':{'minimum_calls':minimum_calls,'minimum_block_seconds':minimum_seconds,
                          'minimum_coverage':coverage,'minimum_covered_samples':samples},
            'scope':'operational capture suitability only; not sensor accuracy, quality or energy ranking'}
