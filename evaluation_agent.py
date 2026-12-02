"""Local evaluation coordinator with fixed tools and guarded paid quality assessment.

Only the capture service can release P2/P3 after frozen prerequisites pass; their
content never reaches this agent. No machine report is academic approval.
"""
import asyncio
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from uuid import UUID, uuid4

import httpx
from pydantic import BaseModel, ConfigDict, Field

from agent import AgentFailure, ENDPOINT, SCOPE, schema_tool
from agent_workflow import CoordinatorPolicy
from catalogue import CATALOGUE
from external import ROOT
from evaluation.experiment import summarize, mistral_quality
from evaluation.experiment.phase_capture import inspect_freeze

QUALITY_FOLDER=ROOT/'data/mistral/p1-open-quality-v3-format-v1'
SNAPSHOT=ROOT/'data/experiment/current'
PREPARED=ROOT/'data/experiment/p1_prepared'


class EvaluationRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    run_id: UUID=Field(default_factory=uuid4)
    allow_paid_quality: bool=False


def sha(path):
    digest=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b''):digest.update(chunk)
    return digest.hexdigest()


def load_json(path):return json.loads(Path(path).read_text())


def verify_materials(snapshot=SNAPSHOT,root=ROOT):
    """Stream sealed file hashes; never parse P2/P3 prompts or references."""
    snapshot=Path(snapshot);root=Path(root)
    public=load_json(root/'evaluation/evidence/partitions-commitment.json')
    local=load_json(snapshot/'commitment.json')
    if public['file_sha256']!=local['file_sha256']:raise ValueError('partition_commitment_mismatch')
    for name,digest in local['file_sha256'].items():
        if Path(name).name!=name or sha(snapshot/name)!=digest:raise ValueError('partition_hash_mismatch')
    return {'verified':True,'counts':public['counts'],'sealed_files_hashed':len(local['file_sha256']),
            'P2_P3_content_parsed':False,'semantic_independence_validated':public['semantic_independence_validated']}


def p1_summary(folder=PREPARED):
    report,_=summarize.summarize(folder)
    return {'source_journal_sha256':report['source_sha256']['journal'],'summary':report['summary'],
            'all_assignments_have_results':report['all_assignments_have_results'],
            'P2_P3_calls':0,'new_generator_calls':0,'quality_consolidated':False}


def quality_state(root=ROOT,folder=QUALITY_FOLDER):
    from evaluation.experiment.p1_completion import selected
    active=selected(root)
    if active is not None:
        return {'active_quality_protocol':active['source_protocol'],'open_controls_passed':True,
                'open_P1_calls':active.get('open_api_calls',120),'open_eligible':120,'open_coverage_complete':True,
                'full_quality_profile_consolidated':True,'assessment_pass_complete':True,
                'all_original_answers_accounted':200,'components':{
                    'code':{'planned':40,'rated':40,'unrated':0},
                    'reasoning':{'planned':40,'rated':40,'unrated':0},
                    'open':{'planned':120,'rated':120,'unrated':0}}}
    old=load_json(Path(root)/'evaluation/evidence/p1-quality-development.json')
    state={'old_pass_eligible':old['initial_local_pass']['rated'],'old_pass_planned':120,
           'old_pass_used_for_operational_quality':False,'v3_prepared':Path(folder,'plan.json').is_file(),
           'v3_controls_passed':False,'v3_P1_calls':0,'v3_eligible':0,'v3_coverage_complete':False}
    state['full_quality_profile_consolidated']=old['consolidated_Q_IA'] is True
    if state['v3_prepared']:
        if Path(folder,'controls-result.json').is_file():state['v3_controls_passed']=mistral_quality.gate(folder)['passed']
        if state['v3_controls_passed']:
            report,_=mistral_quality.report(folder)
            state.update(v3_P1_calls=report['api_calls_P1'],v3_summary=report['summary'],
                         v3_eligible=report['summary']['rated'],
                         v3_coverage_complete=report['completed'] and report['summary']['rated']==120)
    state['components']=component_state(root)
    state['components']['open']={'planned':120,'rated':state['v3_eligible'],
                                 'unrated':120-state['v3_eligible']}
    ledger=Path(root)/'data/experiment/p1_quality_ledger/result.json'
    if ledger.exists():
        value=load_json(ledger)
        for name,digest in value['source_sha256'].items():
            if sha(Path(root)/name)!=digest:raise ValueError('quality_ledger_source_changed')
        state['assessment_pass_complete']=value['assessment_pass_complete']
        state['all_original_answers_accounted']=value['accounted']
        state['full_quality_profile_consolidated']=value['all_cells_twenty_rated'] is True
    return state


def component_state(root=ROOT):
    """Only verified aggregate progress enters the agent context or the interface."""
    result={}
    for kind in ('code','reasoning'):
        folder=Path(root)/f'data/experiment/p1_{kind}_quality'
        if not (folder/'result.json').exists():
            result[kind]={'planned':40,'rated':0,'unrated':40};continue
        report=load_json(folder/'result.json');plan=load_json(folder/'plan.json')
        if sha(folder/'plan.json')!=report['plan_sha256'] or sha(folder/'annotations.json')!=report['annotations_sha256']:
            raise ValueError('quality_component_receipt_changed')
        for name,digest in plan['source_sha256'].items():
            if sha(Path(root)/name)!=digest:raise ValueError('quality_component_source_changed')
        summary=report['summary']
        if report['version']!=f'p1-{kind}-four-axis-v1' or any(type(summary.get(k)) is not int or not 0<=summary[k]<=40 for k in ('planned','rated','unrated')) or summary['planned']!=40 or summary['rated']+summary['unrated']!=40:raise ValueError('quality_component_counts_invalid')
        result[kind]={k:summary[k] for k in ('planned','rated','unrated')}
    return result


def readiness_report(checks,catalogue=None):
    catalogue=catalogue or CATALOGUE
    missing=[]
    if not checks.get('verify_materials',{}).get('verified'):missing.append('material_integrity_not_verified')
    if not checks.get('summarize_p1',{}).get('all_assignments_have_results'):missing.append('P1_capture_not_complete')
    q=checks.get('check_quality',{})
    if not q.get('open_controls_passed',q.get('v3_controls_passed')):missing.append('quality_controls_not_passed')
    if not q.get('open_coverage_complete',q.get('v3_coverage_complete')):missing.append('open_quality_P1_not_complete')
    if not q.get('full_quality_profile_consolidated'):missing.append('quality_profile_not_consolidated')
    if catalogue.mode!='empirical':missing.append('empirical_catalogue_not_activated')
    # These are substantive unavailable results, not implied by an agent's answer.
    if not all(m.eur_per_1k is not None and m.evidence['cost'].kind!='synthetic' for m in catalogue.models):
        missing.append('defensible_cost_profiles_missing')
    missing+=inspect_freeze()['blockers']
    return {'status':'blocked' if missing else 'ready','blockers':missing,
            'P2_P3_released':False,'automatic_catalogue_activation':False,
            'human_or_director_approval_claimed':False}


async def capture_next_phase(checks):
    gate=readiness_report(checks)
    if gate['status']!='ready':return {'status':'blocked','blockers':gate['blockers'],'new_attempts':0}
    parent=ROOT/'data/experiment/post-P1';journal=parent/'P2/capture-journal.jsonl'
    events=mistral_quality.capture.read_lines(journal)
    phase='P2' if sum(e['event']=='result' for e in events)<50 else 'P3'
    command=[sys.executable,'-m','evaluation.experiment.p3_capture','capture','--limit','10'] if phase=='P3' else [sys.executable,str(ROOT/'evaluation/experiment/phase_capture.py'),phase,'--limit','10']
    process=await asyncio.create_subprocess_exec(*command,cwd=ROOT,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.PIPE)
    try:out,err=await process.communicate()
    except asyncio.CancelledError:
        if process.returncode is None:process.terminate()
        await process.wait()
        # The durable active-attempt marker blocks replay; cancellation does not prove inference stopped.
        raise
    if process.returncode!=0:raise AgentFailure('phase_capture_stopped_check_durable_journal')
    return json.loads(out.decode().splitlines()[-1])


async def assess_quality(folder=QUALITY_FOLDER):
    """One fixed full pass; old controls are retained and never pooled."""
    from evaluation.experiment.p1_completion import selected
    active=selected() if Path(folder).resolve()==QUALITY_FOLDER.resolve() else None
    if active is not None:
        return {'active_quality_protocol':active['source_protocol'],'controls':active['open_control_summary'],
                'P1_started':True,'summary':{'planned':120,'rated':120,'unrated':0},
                'P1_calls':active.get('open_api_calls',120),'completed':True,'new_api_calls':0}
    folder=Path(folder)
    if not (folder/'plan.json').exists():mistral_quality.prepare(folder)
    if (folder/'result.json').exists():
        report,_=mistral_quality.report(folder)
        if report['completed']:
            return {'controls':report['control_summary'],'P1_started':True,'summary':report['summary'],
                    'P1_calls':report['api_calls_P1'],'completed':True,'new_api_calls':0,
                    'project_limit_eur':report['project_limit_eur'],
                    'quality_report_sha256':sha(folder/'result.json')}
    plan=mistral_quality.load(folder)
    controls=folder/'controls-result.json'
    if not controls.exists():await mistral_quality.run(folder,'CONTROL')
    gate=mistral_quality.gate(folder)
    if not gate['passed']:
        return {'controls':gate,'P1_started':False,'reason':'quality_controls_failed'}
    await mistral_quality.run(folder,'P1')
    report,_=mistral_quality.report(folder)
    result={'controls':gate,'P1_started':True,'summary':report['summary'],
            'P1_calls':report['api_calls_P1'],'completed':report['completed'],
            'reserved_project_total_eur':report['reserved_project_total_eur'],
            'project_limit_eur':report['project_limit_eur'],'actual_invoiced_eur':None,'quality_report_sha256':None}
    if not (folder/'result.json').exists():mistral_quality.capture.write_new(folder/'result.json',report)
    result['quality_report_sha256']=sha(folder/'result.json')
    return result


NAMES=('inspect_state','verify_materials','summarize_p1','check_quality','assess_open_answers','assess_readiness','capture_next_phase')
TOOLS=[schema_tool(name,description,SCOPE,['scope']) for name,description in zip(NAMES,[
    'Consultar el estado experimental y la autorización de presupuesto.',
    'Verificar por hash las particiones selladas, sin leer su contenido al modelo.',
    'Recalcular el resumen de las 200 respuestas originales P1, sin nuevas inferencias.',
    'Consultar los controles y la cobertura real de calidad, sin combinar jueces.',
    'Si existe autorización explícita: ejecutar los controles del protocolo Mistral preparado y, solo si pasan, la valoración uniforme de P1. Se aplica la configuración de gasto vigente, sin reiniciar el contador.',
    'Comprobar requisitos de catálogo y evaluación final, usando las comprobaciones previas.',
    'Solo con todos los requisitos satisfechos: capturar hasta diez asignaciones locales de la siguiente fase P2/P3 con protocolo congelado y sin reintentos.'
])]+[schema_tool('finish_report','Guardar el informe técnico con el estado calculado.',SCOPE,['scope'])]
SYSTEM='''Eres el agente coordinador LOCAL de evaluación del TFM. Tienes herramientas cerradas; no puedes inventar datos, aprobar controles ni ejecutar comandos. Realiza inspect_state, verify_materials, summarize_p1 y check_quality. Si allow_paid_quality=true y la valoración activa está incompleta, puedes ejecutar assess_open_answers una sola vez. Ese servicio comprueba presupuesto, conserva intentos, aplica controles estrictos y no reintenta fallos. Si no hay autorización, no llames assess_open_answers. Llama assess_readiness tras verificar materiales, resumen y calidad. Si está ready, puedes llamar capture_next_phase una vez; el servicio verifica de nuevo el protocolo congelado y gestiona la partición sin pasar su contenido al modelo. Termina con finish_report. Cada herramienta recibe exactamente {"scope":"current"}. El informe puede quedar blocked: no conviertas controles fallidos, métricas ausentes o aprobación académica pendiente en éxitos. No solicites contenido P2/P3 ni contestes con texto libre.'''


async def run_evaluation(body,*,policy=None,transport=None,progress=None,output_root=None):
    policy=policy or CoordinatorPolicy(timeout_seconds=240)
    folder=Path(output_root or ROOT/'data/evaluation-agent')/str(body.run_id);folder.mkdir(parents=True,exist_ok=False)
    record={'version':'evaluation-coordinator-v3','run_id':str(body.run_id),'created_at':datetime.now(timezone.utc).isoformat(),
            'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
            'status':'running','model':policy.model,'model_digest':None,'steps':[],'checks':{},'reason':None,
            'allow_paid_quality':body.allow_paid_quality,'P2_P3_model_calls':0,'new_generator_calls':0,
            'semantic_or_human_validation_claimed':False}
    (folder/'plan.json').write_text(json.dumps({**record,'source_sha256':{
        n:sha(ROOT/n) for n in ['evaluation_agent.py','evaluation/experiment/mistral_quality.py',
        'evaluation/experiment/summarize.py','evaluation/evidence/partitions-commitment.json']}},indent=2)+'\n')
    messages=[{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps({'allow_paid_quality':body.allow_paid_quality})}]
    seen=set();paid_started=False;capture_started=False;calls=0
    def emit(stage):
        if progress:progress(stage)
    def finalize(status,reason=None):
        record.update(status=status,reason=reason)
        (folder/'report.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
        return record
    try:
        # Per-request model waits are bounded. The paid phase has its own durable journal and budget.
        async with asyncio.timeout(8400 if body.allow_paid_quality else policy.timeout_seconds):
            async with httpx.AsyncClient(base_url=ENDPOINT,timeout=120,trust_env=False,follow_redirects=False,transport=transport) as client:
                tags=(await client.get('/api/tags')).raise_for_status().json().get('models',[])
                model=next((m for m in tags if m.get('name')==policy.model),None)
                if not model or not model.get('digest') or model.get('remote_host') or model.get('remote_model') or 'cloud' in policy.model.lower():raise AgentFailure('installed_local_evaluation_agent_required')
                show=(await client.post('/api/show',json={'model':policy.model})).raise_for_status().json()
                if show.get('remote_host') or show.get('remote_model') or 'tools' not in show.get('capabilities',[]):raise AgentFailure('evaluation_agent_tools_required')
                record['model_digest']=model['digest']
                for turn in range(policy.max_steps):
                    if len(json.dumps(messages).encode())+len(json.dumps(TOOLS).encode())+policy.output_tokens>8192:raise AgentFailure('evaluation_agent_context_limit')
                    emit('planning')
                    data=(await client.post('/api/chat',json={'model':policy.model,'messages':messages,'tools':TOOLS,'stream':False,'keep_alive':'2m',
                        'options':{'temperature':0,'seed':42,'num_ctx':8192,'num_predict':policy.output_tokens}})).raise_for_status().json()
                    if data.get('done') is not True or data.get('done_reason')!='stop':raise AgentFailure('incomplete_evaluation_agent_response')
                    message=data.get('message',{});batch=message.get('tool_calls')
                    if message.get('role')!='assistant' or not isinstance(batch,list) or not batch:raise AgentFailure('evaluation_tool_required')
                    names=[]
                    for entry in batch:
                        fn=entry.get('function',{}) if isinstance(entry,dict) else {}
                        name=fn.get('name')
                        if name not in NAMES+('finish_report',) or fn.get('arguments')!={'scope':'current'}:raise AgentFailure('evaluation_tool_not_allowed')
                        if names and names[-1]=='finish_report':raise AgentFailure('tool_after_report')
                        names.append(name)
                    calls+=len(names)
                    if calls>16:raise AgentFailure('evaluation_tool_limit')
                    record['steps'].append({'turn':turn+1,'tools':[]});messages.append({k:message[k] for k in ('role','content','tool_calls') if k in message})
                    for name in names:
                        emit(name);record['steps'][-1]['tools'].append(name)
                        if name=='inspect_state':
                            observation={'allow_paid_quality':body.allow_paid_quality,'P1_original_results':200,'new_generator_calls_authorized':False,
                                         'P2_P3_release_authorized':False,'next_quality_protocol':quality_state().get('active_quality_protocol','mistral-open-quality-v3-format-v1')}
                        elif name=='verify_materials':observation=verify_materials()
                        elif name=='summarize_p1':
                            if 'verify_materials' not in seen:raise AgentFailure('material_verification_required')
                            observation=p1_summary()
                            # Compact model-facing observation; detailed metrics remain in the local report.
                        elif name=='check_quality':observation=quality_state()
                        elif name=='assess_open_answers':
                            if not body.allow_paid_quality or paid_started or not {'verify_materials','summarize_p1','check_quality'}<=seen:
                                raise AgentFailure('paid_quality_not_authorized')
                            paid_started=True;observation=await assess_quality()
                            record['checks']['check_quality']=quality_state()
                        elif name=='assess_readiness':
                            if not {'verify_materials','summarize_p1','check_quality'}<=seen:raise AgentFailure('evaluation_checks_required')
                            if body.allow_paid_quality and not paid_started and not record['checks'].get('check_quality',{}).get('full_quality_profile_consolidated'):raise AgentFailure('authorized_quality_phase_not_assessed')
                            observation=readiness_report(record['checks'])
                        elif name=='capture_next_phase':
                            if capture_started or 'assess_readiness' not in seen:raise AgentFailure('phase_capture_not_authorized')
                            capture_started=True;observation=await capture_next_phase(record['checks'])
                            record['P2_P3_model_calls']+=observation.get('new_attempts',0)
                            record['new_generator_calls']+=observation.get('new_attempts',0)
                        else:
                            if 'assess_readiness' not in seen:raise AgentFailure('readiness_assessment_required')
                            return finalize(record['checks']['assess_readiness']['status'])
                        seen.add(name);record['checks'][name]=observation
                        (folder/'progress.json').write_text(json.dumps({'stage':name,'steps':record['steps']},ensure_ascii=False,indent=2)+'\n')
                        compact=observation
                        if name=='summarize_p1':compact={k:observation[k] for k in ['all_assignments_have_results','quality_consolidated','new_generator_calls']};compact['results']=observation['summary']['results']
                        messages.append({'role':'tool','tool_name':name,'content':json.dumps(compact,ensure_ascii=False)})
                raise AgentFailure('evaluation_step_limit')
    except (TimeoutError,httpx.TimeoutException):return finalize('failed','evaluation_timeout')
    except AgentFailure as error:return finalize('failed',str(error))
    except (OSError,ValueError,KeyError,TypeError,AttributeError,httpx.HTTPError):return finalize('failed','evaluation_protocol_or_evidence_error')
