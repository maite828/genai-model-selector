# Control de Mistral como evaluador de calidad

El protocolo `mistral-open-quality-v1` se fijó en `cad922389ad1731dddabdb26f3445f8282a0e2f2`: cuatro casos por llamada, razonamiento low, salida máxima 4096 y los mismos textos, rúbrica y lector de estados explícitos. Las 120 respuestas abiertas se contrastaron con el diario local original. Los doce controles reutilizados eran regresión de ingeniería, sin independencia ni calibración humana.

Se ejecutaron tres llamadas de control, con un intento cada una. La primera devolvió cuatro notas; las dos siguientes se truncaron. Solo cuatro de nueve controles ordinarios resultaron elegibles; no se superó el umbral estricto. **No se puntuó P1 con este juez** y no se mezclan las notas con otros protocolos.

Reserva adicional: 0,145728 €. Reserva acumulada del proyecto: 1,165824 € de los 5 € autorizados, sin factura observada. El contador y las cuotas Groq no se reiniciaron. Pensamiento omitido, respuestas decodificadas conservadas antes de interpretar el contenido, diarios y fuentes vinculados por hashes.

[Resultado y límites](../evidence/mistral-quality-controls.json). Los originales permanecen privados. La política de privacidad se modificó después, en b8da457: el capturador rechaza continuar con el antiguo plan sobre fuentes actuales. Para auditar su código se utiliza el commit fijado; no se relajan los hashes ni se repiten llamadas para reconstruir resultados.

Este instrumento no está habilitado para la evaluación final. La consolidación de calidad sigue pendiente. Los controles fallidos se conservan como desarrollo; no se presentan como validación favorable.
