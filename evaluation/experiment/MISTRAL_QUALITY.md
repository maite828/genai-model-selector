# Controles de Mistral como evaluador de calidad

El protocolo `mistral-open-quality-v1` se fijó en `cad922389ad1731dddabdb26f3445f8282a0e2f2`: cuatro casos por llamada, razonamiento low, salida máxima 4096 y los mismos textos, rúbrica y lector de estados explícitos. Las 120 respuestas abiertas se contrastaron con el diario local original. Los doce controles reutilizados eran regresión de ingeniería, sin independencia ni calibración humana.

Se ejecutaron tres llamadas de control, con un intento cada una. La primera devolvió cuatro notas; las dos siguientes se truncaron. Solo cuatro de nueve controles ordinarios resultaron elegibles; no se superó el umbral estricto. **No se puntuó P1 con este juez** y no se mezclan las notas con otros protocolos.

Reserva adicional: 0,145728 €. Reserva acumulada del proyecto: 1,165824 € de los 5 € autorizados, sin factura observada. El contador y las cuotas Groq no se reiniciaron. Pensamiento omitido, respuestas decodificadas conservadas antes de interpretar el contenido, diarios y fuentes vinculados por hashes.

[Resultado y límites](../evidence/mistral-quality-controls.json). Los originales permanecen privados. La política de privacidad se modificó después, en b8da457: el capturador rechaza continuar con el antiguo plan sobre fuentes actuales. Para auditar su código se utiliza el commit fijado; no se relajan los hashes ni se repiten llamadas para reconstruir resultados.

Este instrumento no está habilitado para la evaluación final. La consolidación de calidad sigue pendiente. Los controles fallidos se conservan como desarrollo; no se presentan como validación favorable.

## Protocolo activo v2

La versión v2, fijada en el commit 64aa9e0, usa dos respuestas por llamada y conserva íntegros los originales, referencias, rúbrica, lector y umbrales de la versión anterior. Se planificaron seis llamadas de control y hasta sesenta de P1, con reserva máxima adicional 3,206016 € dentro del mismo tope de proyecto. El cambio se decidió después de observar truncamientos; los controles reutilizados son regresión de ingeniería, no validación independiente. No se modifican ni combinan los resultados v1.

El agente local de evaluación ejecutó los seis controles: cinco llamadas completas y una truncada. Resultado: ocho de nueve controles ordinarios elegibles, ejes exactos 8/9, claridad 8/9, errores centrales 3/3 y abstención ante referencias no utilizables 2/3. **El umbral falló y P1 no se puntuó.** Se conserva cada intento sin reparación ni repetición selectiva. La reserva de estos controles fue 0,291456 €; el contador acumulado observado fue 1,603008 € de 5 €, incluyendo otras dos ejecuciones directas. No es factura observada.

El coordinador posterior audita el resultado y bloquea los pasos que necesitan calidad completa y catálogo empírico. Repetir la auditoría no reinicia controles ni cuotas. [Evidencia v2](../evidence/mistral-quality-controls-v2.json) · [Agente de evaluación](../evidence/evaluation-agent.json).
