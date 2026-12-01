// Presentation follows the executed attempt, independently of selection eligibility.
export function executionFailure(result) {
  const execution=result.execution;
  if(execution?.status!=='failed' && !(result.workflow?.status==='failed' && result.agent?.status!=='failed'))return null;
  const reason=execution?.reason || result.workflow?.reason;
  const attempts=execution?.attempts || [];
  const attempt=attempts[attempts.length-1];
  const model=execution?.model || attempt?.model || 'El modelo';
  const allowed=(result.candidates || []).filter(candidate=>candidate.eligible).length;
  const limit=result.constraints?.output_tokens;
  if(reason==='truncated_response')return {
    badge:'Respuesta incompleta',eyebrow:'LÍMITE DE SALIDA ALCANZADO',title:'La respuesta quedó cortada',
    message:`${model} alcanzó el límite${limit ? ' de '+limit+' tokens' : ' de salida'}. Había ${allowed} candidatos admisibles. Aumenta «Límite de salida» en las opciones avanzadas antes de iniciar una nueva solicitud. El intento fallido queda registrado.`
  };
  return {badge:'No completado',eyebrow:'EJECUCIÓN NO COMPLETADA',title:'No se completó el proceso',
    message:execution?.outcome_unknown ? 'No se conoce si el modelo terminó. El intento está registrado y no se repite automáticamente.' :
      `El proceso se interrumpió${allowed ? ' después de disponer de '+allowed+' candidatos admisibles' : ''}. Los intentos y el motivo quedan registrados.`};
}
