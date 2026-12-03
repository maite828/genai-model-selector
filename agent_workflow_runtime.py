"""Current runtime coordinator; frozen v1 remains reproducible for P2/P3.

V2 finalizes previews after ranking and checks unsupported source references.
These are deterministic safeguards, not additional model autonomy.
"""
import asyncio
import json
import os
import re
import time
import httpx
from agent import AgentFailure, AgentPolicy, ENDPOINT, analyze_with_agent as original_analyze
from agent_workflow import (WorkflowRequest, CoordinatorPolicy, NAMES, TOOLS, SYSTEM,
                            routing_snapshot, select_authorized)
from catalogue import CATALOGUE
from direct import DirectRequest, available_models, execute_direct, remote_profile
from external import blockers
from execution import validate_output, InvalidOutput

VERSION='local-coordinator-v2'
MISSING_SOURCE = re.compile(
    r"\s*(?:resume|resumir|haz un resumen de|summari[sz]e)\s+"
    r"(?:esto|lo anterior|el texto|el documento|el archivo|el PDF|this|the text|the document|the file|the attached document|the attached file)"
    r"(?:\s+(?:adjunto|adjuntado|anterior|attached))?\s*[.!?]?\s*", re.I)


def missing_source(request):
    # The API accepts text only: a bare reference carries no attachment or source.
    return bool(MISSING_SOURCE.fullmatch(request.prompt))


async def analyze_with_agent(request, **kwargs):
    if not missing_source(request):
        return await original_analyze(request, **kwargs)
    record={'version':'source-requirements-v1','status':'needs_clarification',
            'reason':'missing_requirements','disposition_source':'deterministic_input_guard',
            'requested_model':None,'model_digest':None,'steps':[],'tool_calls':0,
            'input_tokens':0,'output_tokens':0,'latency_ms':0,
            'effective_task':request.task,'task_mode':kwargs.get('task_mode','declared'),
            'certainty':None,'certainty_kind':'not_a_model_judgment',
            'privacy_tightened':False,'network_scope':'no_model_call'}
    return request,record,'missing_requirements'


async def run_workflow(body,active,bindings,ledger,*,base=None,policy=None,analyst_policy=None,
                       transport=None,analyst_transport=None,inventory=None,progress=None):
    base=base or CATALOGUE;policy=policy or CoordinatorPolicy();request=body.request
    if base.calibration is not None:
        body=body.model_copy(update={'evidence_mode':'empirical'})
    started=time.perf_counter();inventory=inventory if inventory is not None else (await available_models(active))['models']
    snapshot,gates,identities=routing_snapshot(base,inventory,bindings,body.evidence_mode)
    result=select_authorized(request,snapshot,gates);result['selected']=None;result['status']='abstained'
    result['purpose']='agent_workflow';result['selection_method']='agent_tools_and_deterministic_wsm'
    result['source_catalogue_sha256']=base.digest
    result['source_catalogue_mode']=base.mode
    if body.evidence_mode=='empirical' and base.mode!='empirical':result['metric_source']='empirical-evidence-unavailable'
    result['workflow']={'version':VERSION,'status':'running','coordinator_model':policy.model,'model_digest':None,
                        'evidence_mode':body.evidence_mode,'steps':[],'tool_calls':0,'input_tokens':0,'output_tokens':0,
                        'roles':{'analyst':'local_llm_agent','coordinator':'local_llm_agent','selector':'deterministic_service',
                                 'executor':'bounded_service','verifier':'deterministic_format_and_termination'},
                        'semantic_quality_verified':False,'latency_ms':None,'reason':None}
    workflow=result['workflow'];effective=request;analyzed=False;inspected=False;ranked=False;attempted=False;verified=False
    response=None;execution_status=None
    def emit(stage):
        if progress:progress(stage)
    emit('planning')
    messages=[{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps({'request_text':request.prompt,
                'execute':body.execute,'evidence_mode':body.evidence_mode,'task_mode':request.task_mode},ensure_ascii=False)}]
    def replace_decision(decision):
        preserved={k:result[k] for k in ['id','created_at','purpose','selection_method','source_catalogue_sha256','source_catalogue_mode','workflow']}
        result.update(decision);result.update(preserved)
        if body.evidence_mode=='empirical' and base.mode!='empirical':result['metric_source']='empirical-evidence-unavailable'
    def finish(status,reason=None):
        workflow.update(status=status,reason=reason)
        emit(status)
        if status in ('failed','abstained','needs_clarification') and execution_status!=200:
            result.update(status='abstained',selected=None)
        return result,response,200 if status in ('completed','selected','abstained','needs_clarification') else 409
    try:
        async with asyncio.timeout(policy.timeout_seconds):
            async with httpx.AsyncClient(base_url=ENDPOINT,timeout=min(120,policy.timeout_seconds),trust_env=False,
                                         follow_redirects=False,transport=transport) as client:
                tags=(await client.get('/api/tags')).raise_for_status().json().get('models',[])
                installed=next((m for m in tags if m.get('name')==policy.model),None)
                if not installed or not installed.get('digest') or installed.get('remote_host') or installed.get('remote_model') or 'cloud' in policy.model.lower():
                    raise AgentFailure('installed_local_coordinator_required')
                info=(await client.post('/api/show',json={'model':policy.model})).raise_for_status().json()
                if info.get('remote_host') or info.get('remote_model') or 'tools' not in info.get('capabilities',[]):
                    raise AgentFailure('local_coordinator_tools_required')
                workflow['model_digest']=installed['digest']
                for turn in range(policy.max_steps):
                    if len(json.dumps(messages,ensure_ascii=False).encode())+len(json.dumps(TOOLS).encode())+policy.output_tokens>8192:
                        raise AgentFailure('coordinator_context_limit')
                    data=(await client.post('/api/chat',json={'model':policy.model,'messages':messages,'tools':TOOLS,
                        'stream':False,'keep_alive':'2m','options':{'temperature':0,'seed':42,'num_ctx':8192,'num_predict':policy.output_tokens}})).raise_for_status().json()
                    if data.get('done') is not True or data.get('done_reason')!='stop':raise AgentFailure('incomplete_coordinator_response')
                    for source,target in [('prompt_eval_count','input_tokens'),('eval_count','output_tokens')]:
                        count=data.get(source)
                        if type(count) is not int or count<0:raise AgentFailure('invalid_coordinator_usage')
                        workflow[target]+=count
                    message=data.get('message',{});calls=message.get('tool_calls')
                    if message.get('role')!='assistant' or not isinstance(calls,list) or not calls:raise AgentFailure('coordinator_tool_required')
                    # Validate a complete batch before it can have any execution side effect.
                    parsed=[]
                    for call in calls:
                        fn=call.get('function',{}) if isinstance(call,dict) else {};name=fn.get('name');args=fn.get('arguments')
                        if name not in NAMES+('finish',) or not isinstance(args,dict):raise AgentFailure('invalid_coordinator_tool')
                        if name=='finish':
                            if set(args)!={'status'} or args['status'] not in ['selected','completed','abstained','needs_clarification','failed']:
                                raise AgentFailure('invalid_finish_arguments')
                        elif args!={'scope':'current'}:raise AgentFailure('unexpected_coordinator_arguments')
                        if parsed and parsed[-1][0]=='finish':raise AgentFailure('tool_after_finish')
                        parsed.append((name,args))
                    if workflow['tool_calls']+len(parsed)>policy.max_tool_calls:raise AgentFailure('coordinator_tool_limit')
                    messages.append({k:message[k] for k in ('role','content','tool_calls') if k in message})
                    step={'turn':turn+1,'tools':[]};workflow['steps'].append(step)
                    for name,args in parsed:
                        workflow['tool_calls']+=1;step['tools'].append(name)
                        if name=='analyze_request':
                            if analyzed or attempted:raise AgentFailure('analysis_already_completed')
                            emit('analyzing')
                            effective,analysis,clarification=await analyze_with_agent(request,task_mode=request.task_mode,
                                policy=analyst_policy or AgentPolicy(model=policy.model),catalogue=snapshot,transport=analyst_transport)
                            result['agent']=analysis;analyzed=True
                            if analysis['status']!='completed':
                                result['clarification']={'reason':clarification,'message':'Añade los requisitos o el texto que faltan.'} if clarification else None
                                return finish('needs_clarification' if clarification else 'failed',analysis['reason'])
                            observation={'status':'completed','task':effective.task,'privacy':effective.privacy}
                            emit('selecting')
                        elif name=='inspect_candidates':
                            if not analyzed:raise AgentFailure('analysis_required')
                            inspected=True
                            observation={'evidence_mode':body.evidence_mode,'candidates':[{'id':m.id,'location':m.location,
                                'quality_known':m.quality[effective.task] is not None,'cost_known':m.eur_per_1k is not None,
                                'emissions_known':m.g_per_1k is not None,'blockers':gates[m.id]} for m in snapshot.models]}
                        elif name=='rank_candidates':
                            if not analyzed or not inspected or attempted:raise AgentFailure('inspection_required_before_ranking')
                            replace_decision(select_authorized(effective,snapshot,gates));ranked=True
                            result['analysis'].update(declared_task=request.task,task_source='agent' if request.task_mode=='automatic' else 'declared')
                            observation={'status':result['status'],'selected':result['selected']['id'] if result['selected'] else None,
                                         'admissible':[c['id'] for c in result['candidates'] if c['eligible']]}
                            if not result['selected']:return finish('abstained','no_candidate_with_required_evidence')
                            if not body.execute:
                                workflow['finalization']='deterministic_preview_after_authorized_ranking'
                                return finish('selected')
                        elif name=='execute_selection':
                            if not body.execute or not ranked or not result['selected'] or attempted:raise AgentFailure('execution_not_authorized')
                            attempted=True;winner=result['selected']['id']
                            emit('generating')
                            if winner not in identities:raise AgentFailure('destination_identity_missing')
                            current=select_authorized(effective,snapshot,gates)
                            if not current['selected'] or current['selected']['id']!=winner:raise AgentFailure('decision_changed')
                            # Empirical remote execution additionally rechecks the frozen provider binding.
                            if current['selected']['location']=='remote':
                                config,provider,read_key=remote_profile(winner)
                                key=read_key()
                                if key:os.environ[provider.key_env]=key
                                if config.catalogue_sha256!=base.digest or provider.model!=identities[winner] or blockers(config,base,provider):
                                    raise AgentFailure('empirical_remote_binding_changed')
                            direct_body=DirectRequest(destination_id=winner,request=effective.model_copy(update={
                                'analysis_mode':'declared','task_mode':'declared','min_quality':0}))
                            result['execution']={'status':'failed','reason':'execution_interrupted',
                                'outcome_unknown':True,'attempts':[{'candidate_id':winner,'status':'outcome_unknown'}]}
                            binding=current['selected'].get('local_binding')
                            if binding is not None:
                                execution_record,response,execution_status=await execute_direct(direct_body,ledger,local_binding=binding)
                            else:
                                execution_record,response,execution_status=await execute_direct(direct_body,ledger)
                            result['execution']=execution_record['execution']
                            result['trace'].append('Agente coordinador: ejecución del ganador; sin elección manual de modelo')
                            if execution_status!=200:return finish('failed',result['execution'].get('reason'))
                            observation={'status':'completed','model':result['execution'].get('model'),'format':effective.expected_format}
                        elif name=='verify_result':
                            if execution_status!=200 or response is None:raise AgentFailure('completed_execution_required')
                            emit('verifying')
                            validate_output({'done':True,'done_reason':'stop','response':response},effective.expected_format,effective.output_contract)
                            verified=True;result['verification']={'format_and_termination':'passed','semantic_quality':'not_assessed'}
                            # No further LLM call after verified side effects: deterministic finalization.
                            return finish('completed')
                        else:
                            expected='completed' if verified else 'selected' if ranked and not body.execute and result['selected'] else None
                            if args['status']!=expected:raise AgentFailure('unverified_finish_state')
                            return finish(expected)
                        messages.append({'role':'tool','tool_name':name,'content':json.dumps(observation,ensure_ascii=False)})
                raise AgentFailure('coordinator_step_limit')
    except (TimeoutError,httpx.TimeoutException):return finish('failed','coordinator_timeout')
    except AgentFailure as error:return finish('failed',str(error))
    except (httpx.HTTPError,ValueError,KeyError,TypeError,AttributeError,InvalidOutput):return finish('failed','coordinator_protocol_or_verification_error')
    finally:workflow['latency_ms']=round((time.perf_counter()-started)*1000,3)
