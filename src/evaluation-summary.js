// Render recorded phase counts without turning missing values into successful zeros.
const count = n => Number.isSafeInteger(n) && n >= 0 ? String(n) : '—';
const escape = s => String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export function phaseSummaries(state) {
  const p2=state?.P2, q2=state?.P2_quality, p3=state?.P3, q3=state?.P3_quality, op=state?.P3_op;
  const families={knowledge:'conocimiento',reasoning:'razonamiento',code:'código',summary:'resumen',writing:'redacción'};
  return [
    {title:'P2 · Ajuste',metric:p2?`${count(p2.attempted)} / 50 respuestas`:'Sin registro verificado',
      detail:q2?`${count(q2.rated)} con nota; ${count(q2.unrated)} sin nota.`:'Valoraciones pendientes de verificar.',
      note:q2?`Familias excluidas de P3: ${(q2.disabled_families || []).map(k=>families[k] || k).join(', ') || 'ninguna'}.`:''},
    {title:'P3 · Prueba final',metric:p3?.released?`${count(p3.attempted)} / 150 respuestas`:'Prueba sin liberar',
      detail:q3?`${count(q3.rated)} con nota; ${count(q3.unrated)} sin nota.`:'Valoraciones pendientes de verificar.',
      note:p3?.released?(p3.ready?'Ajuste verificado.':'Registro pendiente de inspección.'):'Requiere validar el ajuste antes de comenzar.'},
    {title:'P3-op · Ejecución',metric:op?`${count(op.recorded)} / ${count(op.planned)} registros`:'Sin registro verificado',
      detail:op?`${count(op.completed)} ejecuciones completadas; ${count(op.abstentions)} abstenciones.`:'Ejecuciones pendientes de verificar.',
      note:op?`${count(op.truncated)} respuestas truncadas. Calidad de las nuevas respuestas sin valorar.`:''}
  ];
}
export function phaseMarkup(state) {
  return phaseSummaries(state).map(p=>`<article><h3>${escape(p.title)}</h3><strong>${escape(p.metric)}</strong><p>${escape(p.detail)}</p><small>${escape(p.note)}</small></article>`).join('');
}
