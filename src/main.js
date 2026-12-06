import {createIcons, Workflow, SlidersHorizontal, Database, History, GitBranch, FlaskConical, LockKeyhole, Cloud, ArrowRight, GitPullRequestArrow, Play, Download, RefreshCw, Trash2, ShieldCheck} from 'lucide';
import './style.css';
import './usability.css';
import {phaseMarkup} from './evaluation-summary.js';
import {executionFailure} from './execution-feedback.js';
import {formatResponse} from './response-format.js';
import {decisionPresentation,rankingObserved,qualityReference,sampleLabel} from './decision-presentation.js';
import {complementarySummary,complementaryMarkup} from './complementary-evidence.js';
import complementaryReceipt from '../evaluation/evidence/arturo-corpus.json';
import complementaryReceiptUrl from '../evaluation/evidence/arturo-corpus.json?url&no-inline';

const icons = {Workflow, SlidersHorizontal, Database, History, GitBranch, FlaskConical, LockKeyhole, Cloud, ArrowRight, GitPullRequestArrow, Play, Download, RefreshCw, Trash2, ShieldCheck};
const $ = (id) => document.getElementById(id);
const escape = (s) => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt = (value, digits=3) => value == null || !Number.isFinite(Number(value)) ? 'N/D' : Number(value).toLocaleString('es-ES', {minimumFractionDigits:digits, maximumFractionDigits:digits});
const exclusionName=(s)=>({empirical_catalogue_required:'Catálogo empírico pendiente',metrics_missing:'Perfil de métricas pendiente',empirical_provider_binding_required:'Proveedor sin vinculación empírica validada',provider_specific_metrics_missing:'Métricas de este proveedor pendientes',free_plan_confirmation_required:'Plan gratuito pendiente de confirmar',credentials_missing:'Credenciales locales pendientes',destination_not_configured:'Destino sin configurar',no_available_destinations:'No hay destinos disponibles'})[s] || s;
const evidenceName = (entry) => ({synthetic:'Sintético',observed:'Observado',estimated:'Estimado',unknown:'Sin evidencia'}[entry?.kind] || 'Sin evidencia');
const profileNames = {balanced:'Equilibrio', quality:'Calidad', cost:'Coste', emissions:'Emisiones'};
const executionNames = {completed:'Generación terminada', failed:'Ejecución fallida', blocked:'Ejecución bloqueada'};
let config, profile='balanced', current=null, busy=false, responseText='', directText='';
function destination(candidate){
  if(!candidate)return null;
  if(candidate.location==='local')return config?.bindings[candidate.id] || null;
  const provider=config?.external?.providers.find(p=>p.candidate_id===candidate.id && p.ready);
  return provider?.model || null;
}
function configuredTarget(candidate){
  if(candidate.location==='local')return config?.bindings[candidate.id] || '';
  return config?.external?.providers.find(p=>p.candidate_id===candidate.id)?.model || '';
}
function providerMarkup(){
  const local=Object.values(config.bindings).filter(Boolean);
  let html=`<article class="provider-item"><h3>Ollama <span class="badge success">Local</span></h3><p>${escape(local.join(' · ') || 'Sin modelos vinculados')}</p><small>Destinos locales vinculados. Consulta su disponibilidad en «Modelos».</small></article>`;
  for(const entry of config.connection_profiles || []){
    if(!entry.providers.length && entry.state!=='invalid')continue;
    const models=entry.providers.map(p=>p.model).join(' · ');
    const executable=entry.active && entry.providers.some(p=>p.ready);
    const test=entry.active && entry.providers.some(p=>p.connection_test_ready);
    const state=entry.state==='invalid'?'Configuración no válida':!entry.active?'Perfil no activo':executable?'Ejecución habilitada':test?'Solo prueba de conexión':'Ejecución no habilitada';
    const reason=entry.state==='invalid'?'Revisar la configuración local.':!entry.active?'Fuera del perfil WSM de esta sesión. Se puede probar desde «Probar modelo».':executable?'Sujeto a privacidad, presupuesto y restricciones.':entry.providers.some(p=>p.blockers.includes('empirical_catalogue_not_bound'))?'La selección remota requiere un catálogo empírico validado. Para probarlo, usa «Probar modelo».':'Revisar credenciales, plan y presupuesto de este perfil.';
    const budget=entry.state==='invalid'?'':entry.mode==='free_only'?'Plan gratuito · API: 0 €':entry.budget_eur==null?'Sin límite total configurado · API de pago':`Tope autorizado del proyecto: ${fmt(entry.budget_eur,2)} €; no indica saldo disponible.`;
    html+=`<article class="provider-item"><h3>${escape(entry.label)} <span class="badge ${executable?'success':'neutral'}">${state}</span></h3><p>${escape(models)}</p><small>${reason} ${budget}</small></article>`;
  }
  return html;
}
const emptyDecision = $('decision').innerHTML;

async function api(path, body, method='POST') {
  const res = await fetch('/api/'+path, {method:body === undefined && method==='POST' ? 'GET' : method,
    headers:{'Content-Type':'application/json', 'X-Session-Token':config?.token || ''},
    ...(body === undefined ? {} : {body:JSON.stringify(body)})});
  const data = await res.json();
  if(!res.ok) {const error=new Error(typeof data.detail === 'string' ? data.detail : 'Revisa los valores de la solicitud.');error.decision=data.decision;throw error;}
  return data;
}
function showError(err) { $('error').textContent=err.message; $('error').hidden=false; }
function requestBody() {
  return {prompt:$('prompt').value, task:$('task').value==='automatic'?'summary':$('task').value,
    analysis_mode:$('agent-mode').checked?'agent':'declared', task_mode:$('task').value==='automatic'?'automatic':'declared', privacy:$('privacy').value,
    allow_remote:$('allow-remote').checked, profile, max_cost:Number($('budget').value),
    min_quality:Number($('min-quality').value)/100, output_tokens:Number($('tokens').value), expected_format:$('expected-format').value};
}
function weights() {
  if(!config)return;
  const w=config.weights[profile];
  ['quality','cost','emissions'].forEach((k,i)=>$('w-'+k).textContent=Math.round(w[i]*100)+'%');
  const canvas=$('weights-chart'), ratio=window.devicePixelRatio || 1;
  const width=canvas.clientWidth;
  canvas.width=width*ratio; canvas.height=13*ratio;
  const ctx=canvas.getContext('2d');ctx.scale(ratio,ratio);
  let x=0;
  w.forEach((v,i)=>{ctx.fillStyle=['#21715d','#ce8069','#c5a24e'][i];ctx.fillRect(x,2,Math.max(0,v*width-3),8);x+=v*width;});
  canvas.setAttribute('aria-label',`Pesos: calidad ${Math.round(w[0]*100)}%, coste ${Math.round(w[1]*100)}%, emisiones ${Math.round(w[2]*100)}%`);
}
function updateForm() {
  if($('task').value==='automatic')$('agent-mode').checked=true;
  $('allow-remote').disabled=$('privacy').value!=='public';
  if($('allow-remote').disabled)$('allow-remote').checked=false;
  $('char-count').textContent=$('prompt').value.length.toLocaleString('es-ES')+' / 20.000';
  $('quality-value').textContent=qualityReference(Number($('min-quality').value)/100);
  $('min-quality').setAttribute('aria-valuetext',$('quality-value').textContent+' en escala de 0 a 1');
  $('output-budget-note').textContent='Salida máxima: '+fmt(Number($('tokens').value),0)+' tokens. Una respuesta larga puede alcanzar este límite.';
  $('privacy-help').textContent=$('privacy').value==='public'?'Los destinos remotos requieren autorización en «Preferencias de selección».':'Los datos internos y sensibles se procesan solo con modelos locales.';
  document.querySelectorAll('[data-profile="emissions"]').forEach(button=>button.disabled=busy || (config && !config.active_criteria.includes('emissions')));
}
function invalidate() {
  current=null;$('agent-progress').textContent='';$('result-placeholder').hidden=false;responseText='';$('answer-card').hidden=true;$('copy-status').textContent='';$('decision-details').open=false;$('run-progress').hidden=true;$('decision').innerHTML=emptyDecision;$('decision-status').textContent='Pendiente';
  $('decision-status').className='badge neutral';$('export').disabled=true;
  $('execution').hidden=true;$('response').hidden=true;$('response').textContent='';$('error').hidden=true;
  updateForm();renderTable();
  if($('empty-summary') && config)$('empty-summary').textContent=`${config.catalog.length} candidatos · WSM`;
}
function renderTable() {
  const candidates=current?.candidates || config?.catalog || [];
  const compared=current && rankingObserved(current);
  $('comparison-body').innerHTML=candidates.map(c=>`<tr class="${current?.selected?.id===c.id?'selected':''}">
    <td>${escape(c.name)}${configuredTarget(c)?`<small>${escape(configuredTarget(c))}</small>`:''}${c.reasons?.length?`<small>${escape([...new Set(c.reasons.map(exclusionName))].join(' · '))}</small>`:''}</td>
    <td><span class="badge ${c.location==='local'?'success':'neutral'}">${c.location==='local'?'Local':'Remoto'}</span></td>
    <td>${compared?qualityReference(c.quality):'—'}</td><td>${compared?fmt(c.cost,5)+' €':'—'}</td>
    <td>${compared?fmt(c.emissions,3)+' gCO₂e':'—'}</td>
    <td>${compared?(c.eligible?`<div class="score-cell"><span class="score-bar"><b style="width:${c.score*100}%"></b></span>${fmt(c.score,3)}</div>`:'Excluido'):'Sin evaluar'}</td></tr>`).join('');
}
function renderDecision() {
  const r=current, c=r.selected, failure=executionFailure(r), presentation=decisionPresentation(r), ranked=rankingObserved(r);
  $('decision-status').textContent=failure?failure.badge:presentation.badge;
  $('result-placeholder').hidden=true;
  $('decision-details').open=!c || !r.execution || !!failure || !!r.clarification || r.agent?.status==='failed';
  $('decision-status').className='badge '+(c && !failure?'success':'warning');
  const allowed=r.candidates.filter(x=>x.eligible).length;
  $('decision').innerHTML=`<div class="winner"><p class="eyebrow">${failure?failure.eyebrow:c?'RESULTADO DE LA SELECCIÓN':presentation.eyebrow}</p>
    <h3>${failure?failure.title:c?escape(c.name):escape(presentation.title)}</h3><p>${failure?escape(failure.message):c?`${r.execution?.fallback_used?'Alternativa local tras un intento fallido':'Mayor puntuación WSM con el perfil '+profileNames[r.constraints.profile].toLowerCase()}. ${allowed} de ${r.candidates.length} candidatos admisibles.`:r.clarification?escape(r.clarification.message):r.agent?.status==='failed'?'El agente local no ha podido completar el análisis. Puedes declarar el tipo de tarea y desactivar el agente.':r.execution?.attempts?.length?'No se ha obtenido una respuesta válida. Los intentos están registrados.':'Ningún candidato cumple todas las restricciones. No se ha ejecutado un modelo generador.'}</p>${!c && !failure && ranked?`<ul class="exclusion-reasons">${[...new Set(r.candidates.flatMap(x=>x.reasons || []))].map(reason=>`<li>${escape(exclusionName(reason))}</li>`).join('')}</ul>`:''}</div>
    ${c?`<div class="decision-metrics"><div><span>Puntuación WSM</span><strong>${fmt(c.score)}</strong><small>Utilidad normalizada</small></div><div><span>Coste estimado</span><strong>${fmt(c.cost,4)} €</strong><small>${evidenceName(c.evidence?.cost)}</small></div><div><span>Emisiones estimadas</span><strong>${fmt(c.emissions,3)}</strong><small>gCO₂e · ${evidenceName(c.evidence?.emissions)}</small></div></div>`:''}
    <ol class="trace"><li><span class="step">1</span><div><strong>Comprobación local de restricciones</strong><small>${r.analysis.input_tokens_estimated} tokens de entrada estimados · ${r.analysis.task_source==='agent'?'Tarea analizada por agente local':'Tarea declarada'}</small></div></li>
    <li><span class="step">2</span><div><strong>${r.analysis.local_only?'Privacidad: solo modelos locales':'Candidatos locales y remotos permitidos'}</strong><small>${r.analysis.sensitive_signal||r.runtime_privacy?.sensitive_signal?'Las reglas locales han detectado contenido sensible.':'Política aplicada antes de la comparación.'}</small></div></li>
    <li><span class="step">3</span><div><strong>${ranked?allowed+' candidatos admisibles':'Comparación no finalizada'}</strong><small>Filtro de privacidad, coste y calidad mínima</small></div></li>
    <li><span class="step">4</span><div><strong>${failure?'Fallo registrado':presentation.kind==='clarification'?'Aclaración registrada':c?'Decisión registrada':'Abstención registrada'}</strong><small>${escape(r.catalog_version)} · Sin guardar el contenido</small></div></li></ol>`;
  $('export').disabled=false;
  $('execution').hidden=!c || r.execution?.status==='completed';
  if(c){
    const binding=destination(c);
    $('execute-btn').hidden=!!r.workflow;$('execute-btn').disabled=!binding;
    $('execute-btn').lastChild.textContent=c.location==='local'?'Ejecutar en Ollama':`Ejecutar ${configuredTarget(c) || 'en proveedor externo'}`;
    $('execution-note').textContent=binding?`Destino ${c.location==='local'?'local':'externo'}: ${binding}. Calidad: ${evidenceName(c.evidence?.quality).toLowerCase()}.`:
      c.location==='remote'?'Conexión externa preparada y desactivada. Presupuesto API: '+fmt(config.api_budget_eur,2)+' €.':'Modelo Ollama sin vincular. Solo selección, sin generación.';
  }
  if(r.agent){
    const panel=document.createElement('div');panel.className='agent-result';
    const inputGuard=r.agent.disposition_source==='deterministic_input_guard' && r.agent.network_scope==='no_model_call';
    const status={completed:'Análisis completado',needs_clarification:'Necesita aclaración',failed:'Análisis no completado'}[r.agent.status]||r.agent.status;
    panel.innerHTML=`<h4>${inputGuard?'Comprobación de requisitos':'Agente local'} · ${escape(status)}</h4><p>${escape(r.clarification?.message || 'Tipo de tarea: '+({knowledge:'Conocimiento',reasoning:'Razonamiento',code:'Código',summary:'Resumen',writing:'Redacción'})[r.agent.effective_task])}</p><small>${inputGuard?'Sin inferencia del analista':escape(r.agent.requested_model || 'Modelo no informado')} · ${fmt(r.agent.latency_ms/1000,2)} s</small><ol>${r.agent.steps.map(step=>`<li>${step.tools.map(name=>escape(({inspect_request:'Revisó la solicitud',inspect_catalogue:'Consultó el catálogo',inspect_models:'Comprobó los modelos locales',submit_analysis:'Concluyó el análisis',request_clarification:'Pidió una aclaración'})[name]||'Herramienta de análisis')).join(' → ')}</li>`).join('')}</ol>`;
    $('decision').append(panel);
  }
  if(r.workflow){
    const panel=document.createElement('div');panel.className='agent-result';
    const labels={analyze_request:r.agent?.network_scope==='no_model_call'?'Solicitó comprobar la información de entrada':'Delegó al analista local',inspect_candidates:'Consultó candidatos y evidencia',rank_candidates:'Solicitó la selección WSM',execute_selection:'Ejecutó el ganador autorizado',verify_result:'Comprobó formato y terminación',finish:'Finalizó'};
    const states={completed:'Completado',selected:'Seleccionado',abstained:'Abstención',needs_clarification:'Necesita aclaración',failed:'No completado'};
    panel.innerHTML=`<h4>Agente coordinador · ${escape(states[r.workflow.status] || r.workflow.status)}</h4><p>${r.workflow.evidence_mode==='demonstration'?'Demostración local con métricas sintéticas; no es evaluación científica.':'Referencias P1 y coste estimado. Los destinos sin métricas quedan excluidos; la verificación comprueba formato y terminación.'}</p><small>${escape(r.workflow.coordinator_model)} · ${fmt(r.workflow.latency_ms/1000,2)} s</small><ol>${r.workflow.steps.map(step=>`<li>${step.tools.map(t=>escape(labels[t] || 'Herramienta autorizada')).join(' → ')}</li>`).join('')}</ol>${r.workflow.reason?`<p>Motivo: ${escape(({truncated_response:failure?.message || 'La respuesta alcanzó el límite de salida.',no_candidate_with_required_evidence:'No hay modelos que cumplan las restricciones y la evidencia requeridas.',coordinator_timeout:'Se agotó el tiempo del flujo; consulta si hay un intento con resultado desconocido.',coordinator_context_limit:'La solicitud y observaciones superan el límite del coordinador.',missing_requirements:'Falta el documento o texto que se debe resumir.'})[r.workflow.reason] || r.workflow.reason)}</p>`:''}`;
    $('decision').append(panel);
    $('execution-note').textContent='Selección y ejecución coordinadas por agentes locales. Calidad semántica no certificada.';
  }
  renderTable();
}
function setBusy(value){
  busy=value;
  $('route-btn').disabled=value;$('agent-run-btn').disabled=value;$('eval-run').disabled=value;
  $('request-form').setAttribute('aria-busy',String(value));
  $('route-btn').lastChild.textContent=value?'Procesando…':'Comparar sin generar';
  $('agent-run-btn').textContent=value?'Procesando…':'Generar respuesta';
  if(value)$('result-placeholder').hidden=true;
  document.querySelectorAll('#request-form input, #request-form textarea, #request-form select, #request-form .segmented button').forEach(el=>el.disabled=value);
  if(!value)updateForm();
}
$('request-form').addEventListener('submit',async e=>{
  e.preventDefault();if(busy || !config)return;
  const body=requestBody();invalidate();setBusy(true);
  try{current=await api('route',body);renderDecision();}catch(err){showError(err);}finally{setBusy(false);}
});
document.querySelectorAll('[data-profile]').forEach(btn=>btn.addEventListener('click',()=>{
  profile=btn.dataset.profile;document.querySelectorAll('[data-profile]').forEach(b=>{b.classList.toggle('chosen',b===btn);b.setAttribute('aria-pressed',String(b===btn));});weights();invalidate();
}));
$('request-form').addEventListener('input',e=>{if(e.target.id!=='example')invalidate();});
$('example').addEventListener('change',()=>{
  const kind=$('example').value;if(!kind)return;
  const samples={summary:'Resume en cinco puntos las ventajas y limitaciones del trabajo en equipo en un proyecto de investigación.',private:'Redacta un resumen de esta historia clínica ficticia de un paciente para una revisión interna. No hay datos reales.',code:'Escribe una función en Python que elimine duplicados de una lista conservando el orden.',abstain:'Explica en una frase qué es una red neuronal.'};
  $('prompt').value=samples[kind];$('task').value=kind==='code'?'code':kind==='abstain'?'knowledge':'summary';
  $('privacy').value=kind==='private'?'sensitive':'public';$('allow-remote').checked=false;
  $('budget').value=kind==='abstain'?'0':'0.02';$('min-quality').value='0';invalidate();
});
$('export').addEventListener('click',()=>download(current));
function download(data){
  const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download=`decision-${data.id}.json`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
$('execute-btn').addEventListener('click',async()=>{
  if(busy || !current?.selected)return;
  const external=current.selected.location==='remote';
  if(!confirm(external?(config.external.mode==='free_only'?'¿Enviar esta solicitud pública a Groq con el plan Free confirmado? Se contará un intento de la cuota gratuita.':'¿Enviar esta solicitud pública al proveedor externo configurado? Se reservará presupuesto de API.'):'¿Ejecutar esta solicitud en el modelo local de Ollama? Puede tardar y consumir recursos del equipo.'))return;
  $('execute-btn').disabled=true;setBusy(true);$('error').hidden=true;
  $('response').hidden=true;$('response').textContent='';
  try{const result=await api('execute',requestBody());current=result.decision;renderDecision();showResponse(result.response);const ex=current.execution;const parts=ex.reasoning_tokens==null?'':` · razonamiento ${ex.reasoning_tokens} · respuesta ${ex.answer_tokens??'N/D'}`;$('execution-note').textContent=`Respuesta ${external?'externa':'local'} · ${fmt(ex.latency_ms/1000,2)} s · ${ex.output_tokens??'N/D'} tokens de salida${parts} · Energía no medida`;}catch(err){if(err.decision){current=err.decision;renderDecision();}showError(err);}finally{setBusy(false);$('execute-btn').disabled=!destination(current?.selected);}
});
async function showHistory(){
  const rows=await api('history');
  $('history-list').innerHTML=rows.length?rows.map(r=>`<div class="history-row"><div><strong>${escape(r.purpose==='agent_workflow'?'Flujo agéntico · '+(r.execution?.model || r.selected?.name || decisionPresentation(r).badge):r.purpose==='direct_trial'?'Prueba directa · '+(r.execution?.model || r.execution?.requested_model || r.selected?.name || 'Sin completar'):r.purpose?'Prueba de conexión Groq':r.selected?.name||'Abstención')} <span class="badge neutral">${decisionPresentation(r).badge}</span></strong><small>${escape(new Date(r.created_at).toLocaleString('es-ES'))} · ${profileNames[r.constraints.profile]} · ${escape(r.id.slice(0,8))}</small></div><button class="icon-button history-download" data-id="${r.id}" title="Descargar decisión" aria-label="Descargar decisión ${r.id.slice(0,8)}"><i data-lucide="download"></i></button></div>`).join(''):'<div class="empty-decision"><h3>Aún no hay decisiones</h3><p>Compara modelos o genera una respuesta desde «Resolver» para crear un registro.</p></div>';
  document.querySelectorAll('.history-download').forEach(btn=>btn.addEventListener('click',()=>download(rows.find(r=>r.id===btn.dataset.id))));createIcons({icons});
}
async function checkHealth(){
  $('health').textContent='Comprobando conexión…';
  try{const h=await api('health');$('health').textContent=h.ollama?`Ollama disponible · ${h.models.length} modelos instalados${h.models.length?' · '+h.models.join(', '):''}`:'Ollama no está activo. La selección con el catálogo de demostración sigue disponible.';}catch(err){$('health').textContent=err.message;}
}
const viewTitles={workspace:'Resolver una consulta',direct:'Probar un modelo',evaluation:'Evaluación y resultados',catalog:'Modelos y conexiones',history:'Historial de decisiones',method:'Guía de uso'};
async function openView(id,focus=true){
  if(!viewTitles[id])return;
  document.querySelectorAll('.view').forEach(el=>el.hidden=el.id!==id);
  document.querySelectorAll('.nav').forEach(el=>{const active=el.dataset.view===id;el.classList.toggle('active',active);if(active)el.setAttribute('aria-current','page');else el.removeAttribute('aria-current');});
  $('view-title').textContent=viewTitles[id];document.title=viewTitles[id]+' | Selector';
  if(focus)$('view-title').focus({preventScroll:false});
  if(id==='workspace')weights();if(id==='direct')await refreshDirect();if(id==='evaluation')await refreshEvaluationSummary();
  try{if(id==='history')await showHistory();if(id==='catalog')await checkHealth();}catch(err){const el=id==='history'?$('history-list'):$('health');el.textContent=err.message;}
}
document.querySelectorAll('[data-view]').forEach(btn=>btn.addEventListener('click',()=>openView(btn.dataset.view)));
document.querySelectorAll('[data-open-view]').forEach(btn=>btn.addEventListener('click',()=>openView(btn.dataset.openView)));
document.querySelectorAll('.guide-links a').forEach(link=>link.addEventListener('click',event=>{event.preventDefault();const detail=document.querySelector(link.getAttribute('href'));detail.open=true;detail.querySelector('summary').focus();detail.scrollIntoView({block:'start',behavior:'smooth'});}));
$('clear-history').addEventListener('click',async()=>{if(confirm('¿Borrar todas las decisiones guardadas en este equipo?')){try{await api('history',undefined,'DELETE');await showHistory();}catch(err){$('history-list').textContent=err.message;}}});
$('refresh-health').addEventListener('click',checkHealth);
$('show-connections').addEventListener('click',()=>document.querySelector('[data-view="catalog"]').click());
$('test-external-btn').addEventListener('click',async()=>{
  const button=$('test-external-btn');button.disabled=true;
  $('external-test-result').textContent='Probando con una solicitud pública fija…';
  try{
    const result=await api('external/test',{});
    $('external-test-result').textContent=`Conexión completada · ${fmt(result.decision.execution.latency_ms/1000,2)} s · ${result.response}\nPrueba de conexión; no mide la calidad del modelo.`;
  }catch(err){$('external-test-result').textContent='Prueba no completada. Comprueba el plan Free, la clave y el intervalo de 30 segundos. No se reintentará automáticamente.';}
  finally{button.disabled=!config.external?.providers.some(p=>p.connection_test_ready);}
});
new ResizeObserver(weights).observe($('weights-chart'));
createIcons({icons});updateForm();
async function initialize(){try{
  config=await api('config');weights();renderTable();
  $('catalog-version').textContent=config.version;
  $('external-status').textContent=`Conexión externa preparada · ${config.remote_execution?'Habilitada para los destinos configurados':'Desactivada'} · Presupuesto API: ${fmt(config.api_budget_eur,2)} €`;
  if(config.external?.mode==='free_only'){
    const provider=config.external.providers.find(p=>p.id==='groq-free');
    const reasons=provider?.connection_test_blockers || [];
    const state=reasons.includes('free_plan_confirmation_required')?'Pendiente de confirmar plan Free':reasons.includes('credentials_missing')?'Pendiente de clave':provider?.connection_test_ready?'Lista para probar; calidad pendiente de caracterización':'Desactivada';
    $('external-status').textContent=`Groq · ${provider?.model || ''} · ${state} · API: 0 € · Máximo ${config.external.free_daily_limit} intentos/día`;
  }
  $('test-external-btn').hidden=!config.external?.providers.some(p=>p.id==='groq-free');
  $('test-external-btn').disabled=!config.external?.providers.some(p=>p.connection_test_ready);
  $('provider-summary').innerHTML=providerMarkup();
  $('external-status').innerHTML=providerMarkup();
  if(config.catalog_mode==='empirical'){
    $('catalog-state').textContent='Catálogo de caracterización';
    $('catalog-evidence').textContent=config.catalog.some(c=>Object.values(c.quality).some(v=>v==null)||c.eur_per_1k==null)?'Datos pendientes de caracterización.':'Valores con procedencia declarada.';
  }
  if(config.calibration){
    $('catalog-state').textContent='Referencias P1 activadas';
    $('catalog-evidence').textContent='Calidad de referencia · Coste estimado · Emisiones sin datos · Resultados en Evaluación';
    $('agent-demo').checked=false;
    $('agent-demo').closest('label').hidden=true;
    $('demo-help').textContent='El selector usa Llama y Qwen caracterizados en P1 (20 respuestas por familia y modelo, salida máxima de referencia: 512 tokens). Coste bajo supuestos de 20 W y 6.000 horas de uso; no es una medición ni una garantía. Los demás modelos siguen disponibles en «Probar modelo».';
    $('quality-method').textContent='Q_IA media de P1: 20 valoraciones por familia y modelo, con intervalos bootstrap descriptivos. Combina comprobaciones objetivas y una rúbrica aplicada con modelos evaluadores, sin calibración humana independiente. La escala de 0 a 1 no representa una probabilidad de acierto.';
    $('cost-method').textContent='Coste estimado con 20 W y 6.000 horas activas, electricidad y amortización. Entrada aproximada por caracteres y salida máxima solicitada; no son tokens facturados ni consumo medido. Emisiones desconocidas y excluidas del cálculo.';
  }
  $('catalog-list').innerHTML=config.catalog.map(c=>{const q=Object.values(c.quality).filter(v=>v!=null);return `<div class="catalog-row"><div><h3>${escape(c.name)}</h3><span class="badge ${c.location==='local'?'success':'neutral'}">${c.location==='local'?'Local':'Remoto'}</span><small class="catalog-binding">${escape(configuredTarget(c))}</small></div><div><small>Q_IA · ${evidenceName(c.evidence?.quality)} · ${sampleLabel(c)}</small><strong>${q.length?qualityReference(Math.min(...q))+'–'+qualityReference(Math.max(...q)):'N/D'}</strong></div><div><small>€/1.000 unidades estimadas · ${evidenceName(c.evidence?.cost)}</small><strong>${fmt(c.eur_per_1k,3)}</strong></div><div><small>gCO₂e/1.000 tokens · ${evidenceName(c.evidence?.emissions)}</small><strong>${fmt(c.g_per_1k,2)}</strong></div></div>`;}).join('');
  updateForm();if($('empty-summary'))$('empty-summary').textContent=`${config.catalog.length} candidatos · WSM`;
}catch(err){showError(err);$('route-btn').disabled=true;}}
initialize();

let directModels=[], directRecord=null;
const directReason=(code)=>({privacy_or_selection_blocked:'Los datos internos, sensibles o detectados por las reglas locales no pueden enviarse a un proveedor remoto.',free_quota_interval_or_duplicate:'Cuota gratuita agotada o intervalo mínimo de 30 segundos. No se ha reintentado.',budget_exhausted_or_duplicate:'El presupuesto de proyecto no permite otra reserva. No se ha reintentado.',request_budget_insufficient_for_reservation:'Aumenta la reserva máxima de esta solicitud dentro del presupuesto autorizado.',output_limit_exceeded:'Reduce el límite de salida al máximo admitido por este proveedor.',input_limit_exceeded:'La solicitud supera el tamaño admitido por este proveedor.',truncated_response:'La respuesta alcanzó el límite de salida. Se conserva el intento como fallido.',timeout:'Se agotó el tiempo de espera. No se conoce si la inferencia terminó; no se reintenta automáticamente.',credentials_missing:'Falta la clave privada local.',free_plan_confirmation_required:'Es necesario renovar la confirmación del plan gratuito.',destination_not_configured:'Este proveedor no está configurado correctamente.',provider_http_error:'El proveedor rechazó la solicitud. Consulta el estado HTTP en la traza.',model_profile_mismatch:'La versión instalada no coincide con la caracterizada en P1. No se ha generado una respuesta.',local_model_required:'El modelo debe estar instalado localmente y no depender de una conexión cloud.'}[code] || 'La prueba no se ha completado. Motivo: '+(code || 'desconocido'));
function updateDirect(){
  const model=directModels.find(m=>m.id===$('direct-model').value);
  $('direct-remote').disabled=model?.location!=='remote' || $('direct-privacy').value!=='public' || busy;
  $('direct-remote').closest('label').hidden=model?.location!=='remote';
  if($('direct-privacy').value!=='public')$('direct-remote').checked=false;
  const blockedRemote=model?.location==='remote' && ($('direct-privacy').value!=='public' || !$('direct-remote').checked);
  $('direct-run').disabled=busy || !model?.ready || blockedRemote;
  $('direct-status').textContent=blockedRemote?'Para usar este modelo remoto, elige datos públicos y autoriza el envío de esta consulta.':!model?'Sin destino disponible.':!model.ready?model.blockers.map(directReason).join(' '):model.location==='local'?'Modelo local instalado. Un intento, sin cambiar de modelo.':'Solo solicitudes públicas autorizadas. Un intento; consumo registrado en el proyecto.';
}
async function refreshDirect(){
  if(busy)return;
  const previous=$('direct-model').value;
  try{
    const result=await api('direct/models');directModels=result.models;
    $('direct-model').innerHTML=['local','remote'].map(location=>`<optgroup label="${location==='local'?'Modelos locales instalados':'Proveedores remotos'}">${directModels.filter(m=>m.location===location).map(m=>`<option value="${escape(m.id)}">${escape(m.provider+' · '+m.model)}${m.ready?'':' · No disponible'}</option>`).join('')}</optgroup>`).join('');
    if(directModels.some(m=>m.id===previous))$('direct-model').value=previous;
    updateDirect();
  }catch(err){$('direct-status').textContent=err.message;$('direct-run').disabled=true;}
}
$('refresh-direct').addEventListener('click',refreshDirect);
$('direct-model').addEventListener('change',()=>{
  const model=directModels.find(m=>m.id===$('direct-model').value);
  const limit=model?.output_token_ceiling || 4096;
  $('direct-tokens').max=limit;$('direct-tokens').value=Math.min(Number($('direct-tokens').value),limit);
  updateDirect();
});
$('direct-privacy').addEventListener('change',updateDirect);
$('direct-remote').addEventListener('change',updateDirect);
$('direct-form').addEventListener('input',()=>{
  if(busy)return;
  directRecord=null;directText='';$('copy-direct').hidden=true;$('copy-direct-status').textContent='';$('direct-export').disabled=true;
  $('direct-response').hidden=true;$('direct-response').textContent='';$('direct-error').hidden=true;
  $('direct-progress').textContent='Solicitud modificada. Sin ejecutar.';
});
$('direct-export').addEventListener('click',()=>directRecord && download(directRecord));
$('direct-form').addEventListener('submit',async e=>{
  e.preventDefault();if(busy)return;
  const body={destination_id:$('direct-model').value,request:{prompt:$('direct-prompt').value,privacy:$('direct-privacy').value,allow_remote:$('direct-remote').checked,expected_format:$('direct-format').value,output_tokens:Number($('direct-tokens').value),max_cost:Number($('direct-budget').value)}};
  setBusy(true);document.querySelectorAll('#direct-form input,#direct-form textarea,#direct-form select,#direct-form button').forEach(el=>el.disabled=true);$('refresh-direct').disabled=true;
  $('direct-error').hidden=true;$('direct-response').hidden=true;$('direct-response').textContent='';directText='';$('copy-direct').hidden=true;$('copy-direct-status').textContent='';directRecord=null;
  $('direct-progress').textContent='Ejecutando el modelo elegido… Puede tardar varios minutos. No cierres la página para repetir el envío.';
  try{
    const result=await api('direct/execute',body);directRecord=result.decision;
    directText=result.response;$('direct-response').innerHTML=formatResponse(result.response,$('direct-format').value);$('direct-response').hidden=false;$('copy-direct').hidden=false;
    const ex=directRecord.execution;
    $('direct-progress').textContent=`Generación terminada · Contenido no validado. ${ex.model} · ${fmt(ex.latency_ms/1000,2)} s · ${ex.output_tokens??'N/D'} tokens de salida${ex.reasoning_tokens==null?'':` · ${ex.reasoning_tokens} de razonamiento · ${ex.answer_tokens??'N/D'} de respuesta`} · Reserva API: ${ex.reserved_eur==null?'N/D':fmt(ex.reserved_eur,6)+' €'} · Energía y coste local sin medir.`;
  }catch(err){
    directRecord=err.decision || null;
    $('direct-error').textContent=directRecord?directReason(directRecord.execution?.reason):err.message;$('direct-error').hidden=false;
    $('direct-progress').textContent='Prueba no completada. No se ha cambiado de modelo ni reintentado automáticamente.';
  }finally{
    setBusy(false);document.querySelectorAll('#direct-form input,#direct-form textarea,#direct-form select,#direct-form button').forEach(el=>el.disabled=false);$('refresh-direct').disabled=false;$('direct-export').disabled=!directRecord;updateDirect();
  }
});

$('agent-run-btn').addEventListener('click',async()=>{
  if(busy || !config)return;
  if(!$('request-form').reportValidity())return;
  const request={...requestBody(),analysis_mode:'agent'};
  const body={run_id:crypto.randomUUID(),request,evidence_mode:$('agent-demo').checked?'demonstration':'empirical',execute:true};
  invalidate();setBusy(true);$('agent-progress').textContent='Solicitud en curso. El progreso aparece junto al resultado.';
  showRunStage('planning');let pollActive=true,pollBusy=false;
  const poll=setInterval(async()=>{if(pollBusy || !pollActive)return;pollBusy=true;try{const state=await api('agent/progress/'+body.run_id);if(pollActive)showRunStage(state.status);}catch{if(pollActive)$('run-stage').textContent='La solicitud sigue en curso; no se ha podido actualizar el progreso.';}finally{pollBusy=false;}},1000);
  try{
    const result=await api('agent/run',body);current=result.decision;renderDecision();
    if(result.response!=null){showResponse(result.response);}
    showRunStage(current.workflow.status);
    $('agent-progress').textContent=current.workflow.status==='completed'?'Respuesta generada. Puedes leerla y copiarla en el resultado.':current.workflow.status==='abstained'?'Abstención: falta evidencia o no se cumplen las restricciones.':'Consulta la traza del coordinador.';
  }catch(err){
    if(err.decision){current=err.decision;renderDecision();}
    showRunStage('failed');showError(err);$('agent-progress').textContent=err.decision?.execution?.reason==='truncated_response'?'Respuesta interrumpida por el límite de salida. Consulta el detalle de la decisión.':'Flujo no completado. Revisa la traza antes de iniciar otro.';
  }finally{pollActive=false;clearInterval(poll);setBusy(false);}
});

let evaluationRecord=null;
const evaluationStage=(s)=>({planning:'El agente está decidiendo la siguiente comprobación',inspect_state:'Revisando el estado experimental',verify_materials:'Verificando las particiones selladas',summarize_p1:'Recalculando el resumen original de P1',check_quality:'Comprobando controles y cobertura de calidad',assess_open_answers:'Evaluando controles y respuestas abiertas con Mistral',assess_readiness:'Comprobando los requisitos de la evaluación final',capture_next_phase:'Capturando un bloque experimental autorizado',blocked:'Informe terminado con requisitos pendientes',failed:'Ejecución no completada',ready:'Comprobaciones terminadas'})[s] || 'Coordinando evaluación';
const evaluationBlocker=(s)=>({material_integrity_not_verified:'Integridad de los materiales sin verificar',P1_capture_not_complete:'Captura original P1 incompleta',quality_controls_not_passed:'Controles del evaluador sin superar',open_quality_P1_not_complete:'Valoración completa de las respuestas abiertas P1 pendiente',quality_profile_not_consolidated:'Perfil de calidad de las cinco familias sin consolidar',empirical_catalogue_not_activated:'Catálogo empírico sin activar',defensible_cost_profiles_missing:'Perfiles de coste defendibles pendientes',final_protocol_freeze_pending:'Protocolo final sin congelar',final_freeze_or_evidence_invalid:'Protocolo final o evidencias sin validar'})[s] || s;
$('eval-export').addEventListener('click',()=>evaluationRecord && download({...evaluationRecord,id:evaluationRecord.run_id}));
$('eval-run').addEventListener('click',async()=>{
  if(busy)return;
  const body={run_id:crypto.randomUUID(),allow_paid_quality:$('eval-paid').checked};
  setBusy(true);$('eval-paid').disabled=true;$('eval-export').disabled=true;evaluationRecord=null;$('eval-report').textContent='';
  $('eval-progress').textContent='Iniciando el agente local…';
  let checking=false;
  const poll=setInterval(async()=>{if(checking)return;checking=true;try{const p=await api('evaluation/progress/'+body.run_id);const n=p.completed_api_calls;$('eval-progress').textContent=evaluationStage(p.status)+(n?.control!=null?` · Controles ${n.control}/6 · Lotes P1 ${n.p1}/60`:'');}catch{}finally{checking=false;}},3000);
  try{
    const result=await api('evaluation/run',body);evaluationRecord=result;
    const gates=result.checks.assess_readiness;
    $('eval-progress').textContent=evaluationStage(result.status);
    const components=result.checks.check_quality?.components || {};
    const labels={code:'Código',reasoning:'Razonamiento',open:'Conocimiento, resumen y redacción'};
    const counts=Object.entries(components).map(([key,v])=>`<li>${escape(labels[key] || key)}: ${Number(v.rated)} de ${Number(v.planned)} respuestas con nota · ${Number(v.unrated)} sin nota</li>`).join('');
    await refreshEvaluationSummary();
    $('eval-report').innerHTML=`${counts?`<h3>Valoración de P1</h3><ul>${counts}</ul>`:''}<h3>${result.status==='blocked'?'Requisitos pendientes':'Estado de la evaluación'}</h3><ul>${(gates?.blockers || []).map(x=>`<li>${escape(evaluationBlocker(x))}</li>`).join('')}</ul><p class="field-note">Consulta arriba el estado de captura de P2. P3 no se libera sin validar su ajuste. El informe no equivale a aprobación académica ni a calidad validada por personas.</p>`;
    $('eval-export').disabled=false;
  }catch(err){$('eval-progress').textContent='La evaluación no se ha completado. No se reintentará automáticamente.';$('eval-report').textContent=err.message;}
  finally{clearInterval(poll);setBusy(false);$('eval-paid').disabled=false;}
});

function renderComplementaryEvidence(){
  const summary=complementarySummary(complementaryReceipt);
  $('complementary-summary').innerHTML=complementaryMarkup(summary);
  $('complementary-export').hidden=!summary;
  if(summary)$('complementary-export').href=complementaryReceiptUrl;
}
renderComplementaryEvidence();

$('eval-refresh').addEventListener('click',refreshEvaluationSummary);
async function refreshEvaluationSummary(){
  $('eval-refresh').disabled=true;
  try{
    const state=await api('evaluation/status');
    $('post-p1-status').innerHTML=phaseMarkup(state);
    const labels={code:'Código',reasoning:'Razonamiento',open:'Conocimiento, resumen y redacción'};
    $('evaluation-summary').innerHTML=Object.entries(state.components).map(([key,v])=>`<article><strong>${Number(v.rated)}<small> / ${Number(v.planned)}</small></strong><span>${escape(labels[key] || key)}</span><small>${Number(v.unrated)} sin nota</small></article>`).join('');
  }catch{ $('evaluation-summary').textContent='No se han podido verificar los resultados. Pulsa «Actualizar resultados» para volver a consultar.';$('post-p1-status').textContent='Fases pendientes de verificar.'; }
  finally{$('eval-refresh').disabled=false;}
}
for(const form of [$('request-form'),$('direct-form')])form.addEventListener('invalid',event=>{const panel=event.target.closest('details');if(panel)panel.open=true;},true);

function showResponse(text){
  responseText=text;$('response').innerHTML=formatResponse(text,current?.constraints?.expected_format || 'text');
  $('response').hidden=false;$('answer-card').hidden=false;$('execution').hidden=true;
  $('answer-status').textContent='Generación terminada · Formato comprobado · Contenido no validado';
  const ex=current?.execution || {};
  $('answer-meta').textContent=[ex.model || current?.selected?.name,ex.output_tokens!=null?ex.output_tokens+' tokens de salida':null].filter(Boolean).join(' · ');
}
function showRunStage(stage){
  const names={not_found:'Iniciando solicitud…',planning:'Preparando el análisis…',analyzing:'Analizando tu solicitud…',selecting:'Seleccionando un modelo admisible…',generating:'Generando la respuesta…',verifying:'Comprobando formato y finalización…',completed:'Generación terminada. El contenido no está validado.',abstained:'No hay un modelo admisible con la evidencia necesaria.',needs_clarification:'Se necesita una aclaración.',failed:'Proceso detenido. Consulta el motivo.',interrupted:'Proceso interrumpido. Consulta el registro antes de repetir.'};
  $('run-progress').hidden=stage==='completed';$('run-stage').textContent=names[stage] || 'Coordinando la solicitud…';
  const order=['analyzing','selecting','generating','verifying'];const index=stage==='completed'?order.length:order.indexOf(stage);
  document.querySelectorAll('#run-progress [data-stage]').forEach((el,i)=>{el.classList.toggle('stage-done',index>i);el.classList.toggle('stage-current',index===i);if(index===i)el.setAttribute('aria-current','step');else el.removeAttribute('aria-current');});
}
async function copyAnswer(text,status){
  if(!text)return;
  try{
    try{if(!navigator.clipboard?.writeText)throw new Error('Clipboard unavailable');await navigator.clipboard.writeText(text);}
    catch{const previous=document.activeElement,field=document.createElement('textarea');field.value=text;field.setAttribute('readonly','');field.style.cssText='position:fixed;left:-10000px;top:0';document.body.append(field);field.select();const copied=document.execCommand('copy');field.remove();previous?.focus();if(!copied)throw new Error('Copy unavailable');}
    status.textContent='Respuesta copiada.';
  }catch{status.textContent='No se ha podido copiar. Selecciona el texto y usa Copiar.';}
}
$('copy-response').addEventListener('click',()=>copyAnswer(responseText,$('copy-status')));
$('copy-direct').addEventListener('click',()=>copyAnswer(directText,$('copy-direct-status')));
