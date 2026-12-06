// Describe recorded outcomes; availability alone is not a completed selection.
export function rankingObserved(record) {
  if(['needs_clarification','failed'].includes(record.agent?.status))return false;
  if(!record.workflow)return true;
  return (record.workflow.steps || []).some(step=>(step.tools || []).includes('rank_candidates'));
}
export function decisionPresentation(record) {
  const workflow=record.workflow?.status, analysis=record.agent?.status;
  if(workflow==='needs_clarification' || analysis==='needs_clarification')return {kind:'clarification',badge:'Aclaración necesaria',title:'Falta información',eyebrow:'ACLARACIÓN NECESARIA'};
  if(analysis==='failed')return {kind:'analysis_failed',badge:'Análisis no completado',title:'No se completó el análisis',eyebrow:'ANÁLISIS NO COMPLETADO'};
  if(workflow==='failed' || ['failed','blocked'].includes(record.execution?.status))return {kind:'failed',badge:'No completado',title:'Proceso no completado',eyebrow:'PROCESO NO COMPLETADO'};
  if(record.execution?.status==='completed')return {kind:'completed',badge:'Generación terminada',title:'Generación terminada',eyebrow:'GENERACIÓN TERMINADA'};
  if(record.selected)return {kind:'selected',badge:'Modelo seleccionado',title:'Modelo seleccionado',eyebrow:'RESULTADO DE LA SELECCIÓN'};
  return {kind:'abstained',badge:'Sin modelo admisible',title:'No hay un modelo que cumpla las condiciones',eyebrow:'SIN CANDIDATOS ADMISIBLES'};
}
export function qualityReference(value) {
  return typeof value==='number' && Number.isFinite(value)?value.toLocaleString('es-ES',{minimumFractionDigits:3,maximumFractionDigits:3}):'N/D';
}
export function sampleLabel(candidate) {
  const values=Object.values(candidate.quality_samples || {}).filter(n=>Number.isInteger(n) && n>0);
  if(!values.length)return 'n sin informar';
  const lo=Math.min(...values),hi=Math.max(...values);
  return `n=${lo===hi?lo:lo+'–'+hi}/familia`;
}
