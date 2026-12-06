// A documented complementary receipt is separate from live core progress.
const count = n => Number.isSafeInteger(n) && n >= 0;
export function complementarySummary(receipt) {
  if(receipt?.version !== 'arturo-complementary-audit-v1' || receipt.ready !== true)return null;
  const {partitions, guard_diagnostic: guard, reference_calibration: reference} = receipt;
  const names = ['P1','P2','P3','piloto'];
  if(!count(receipt.requests) || !receipt.requests || !partitions || !guard || !reference)return null;
  if(names.some(name => !count(partitions[name]?.requests)))return null;
  if(names.reduce((n,name) => n + partitions[name].requests,0) !== receipt.requests)return null;
  const confusion = guard.confusion;
  if(!confusion || ['TP','FN','FP','TN'].some(key => !count(confusion[key])))return null;
  if(!count(guard.cases) || !guard.cases || Object.values(confusion).reduce((a,b) => a+b,0) !== guard.cases)return null;
  if(guard.cases !== partitions.P1.requests + partitions.piloto.requests)return null;
  if(!count(reference.cases) || !reference.cases || !count(reference.passed_cases) ||
      reference.passed_cases > reference.cases || !count(reference.passed_assertions))return null;
  if(guard.independent_annotation !== false || receipt.kappa_verified !== false ||
      receipt.original_rater_columns_available !== false || receipt.core_changed !== false)return null;
  const date = receipt.received_date_local;
  if(typeof date !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(date))return null;
  const parsed = new Date(date+'T12:00:00Z');
  if(!Number.isFinite(parsed.getTime()) || parsed.toISOString().slice(0,10) !== date)return null;
  return {requests:receipt.requests, partitions, guard, reference,
    date:parsed.toLocaleDateString('es-ES',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'})};
}

export function complementaryMarkup(summary) {
  if(!summary)return '<p class="field-note" role="status">El resumen complementario no está disponible. Los resultados del experimento principal se consultan arriba.</p>';
  const {requests,partitions,guard,reference,date} = summary;
  const {TP,FN,FP,TN} = guard.confusion;
  return `<p class="field-note">Revisión documentada del ${date}. Consultarla no vuelve a comprobar los originales ni ejecuta modelos.</p>
    <div class="evaluation-summary complementary-summary">
      <article><strong>${requests}</strong><span>Preguntas del corpus</span><small>Conocimiento, razonamiento y código</small></article>
      <article><strong>${guard.cases}</strong><span>Casos del diagnóstico de privacidad</span><small>Caracterización y piloto</small></article>
      <article><strong>${reference.cases}</strong><span>Ejercicios con solución de referencia comprobada</span><small>Controles del corrector de código</small></article>
    </div>
    <details class="disclosure" id="complementary-details"><summary>Ver resultados y límites</summary>
      <h3>Diagnóstico de privacidad</h3>
      <p class="field-note">Comparación con las etiquetas suministradas, sin revisión independiente. El detector no se reajustó con estos resultados.</p>
      <dl class="complementary-metrics">
        <div><dt>Casos sensibles detectados</dt><dd>${TP}</dd></div>
        <div><dt>Casos sensibles no detectados</dt><dd>${FN}</dd></div>
        <div><dt>Falsas alarmas</dt><dd>${FP}</dd></div>
        <div><dt>Casos no sensibles reconocidos</dt><dd>${TN}</dd></div>
      </dl>
      <h3>Comprobaciones del corrector de código</h3>
      <p class="field-note">${reference.passed_cases} de ${reference.cases} soluciones de referencia superaron ${reference.passed_assertions} comprobaciones en un entorno sin red. Son controles del corrector; no son respuestas nuevas generadas por modelos.</p>
      <h3>Reparto de este corpus</h3>
      <dl class="complementary-metrics">
        <div><dt>Caracterización</dt><dd>${partitions.P1.requests}</dd></div>
        <div><dt>Validación</dt><dd>${partitions.P2.requests}</dd></div>
        <div><dt>Reserva de prueba</dt><dd>${partitions.P3.requests}</dd></div>
        <div><dt>Piloto</dt><dd>${partitions.piloto.requests}</dd></div>
      </dl>
      <p class="field-note">Estos conjuntos pertenecen al corpus complementario. Validación y reserva quedan fuera del diagnóstico del detector y de las ejecuciones de código.</p>
      <p class="field-note">El acuerdo entre revisores sigue pendiente de comprobar: faltan ambas anotaciones originales. Tampoco se ha validado la independencia semántica entre preguntas.</p>
    </details>`;
}
