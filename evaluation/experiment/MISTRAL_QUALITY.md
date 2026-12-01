# Controles de Mistral como evaluador de calidad

El protocolo `mistral-open-quality-v1` se fijó en `cad922389ad1731dddabdb26f3445f8282a0e2f2`: cuatro casos por llamada, razonamiento low, salida máxima 4096 y los mismos textos, rúbrica y lector de estados explícitos. Las 120 respuestas abiertas se contrastaron con el diario local original. Los doce controles reutilizados eran regresión de ingeniería, sin independencia ni calibración humana.

Se ejecutaron tres llamadas de control, con un intento cada una. La primera devolvió cuatro notas; las dos siguientes se truncaron. Solo cuatro de nueve controles ordinarios resultaron elegibles; no se superó el umbral estricto. **No se puntuó P1 con este juez** y no se mezclan las notas con otros protocolos.

Reserva adicional: 0,145728 €. Reserva acumulada del proyecto: 1,165824 € de los 5 € autorizados, sin factura observada. El contador y las cuotas Groq no se reiniciaron. Pensamiento omitido, respuestas decodificadas conservadas antes de interpretar el contenido, diarios y fuentes vinculados por hashes.

[Resultado y límites](../evidence/mistral-quality-controls.json). Los originales permanecen privados. La política de privacidad se modificó después, en b8da457: el capturador rechaza continuar con el antiguo plan sobre fuentes actuales. Para auditar su código se utiliza el commit fijado; no se relajan los hashes ni se repiten llamadas para reconstruir resultados.

Este instrumento no está habilitado para la evaluación final. La consolidación de calidad sigue pendiente. Los controles fallidos se conservan como desarrollo; no se presentan como validación favorable.

## Protocolo v2

La versión v2, fijada en el commit 64aa9e0, usa dos respuestas por llamada y conserva íntegros los originales, referencias, rúbrica, lector y umbrales de la versión anterior. Se planificaron seis llamadas de control y hasta sesenta de P1, con reserva máxima adicional 3,206016 € dentro del mismo tope de proyecto. El cambio se decidió después de observar truncamientos; los controles reutilizados son regresión de ingeniería, no validación independiente. No se modifican ni combinan los resultados v1.

El agente local de evaluación ejecutó los seis controles: cinco llamadas completas y una truncada. Resultado: ocho de nueve controles ordinarios elegibles, ejes exactos 8/9, claridad 8/9, errores centrales 3/3 y abstención ante referencias no utilizables 2/3. **El umbral falló y P1 no se puntuó.** Se conserva cada intento sin reparación ni repetición selectiva. La reserva de estos controles fue 0,291456 €; el contador acumulado observado fue 1,603008 € de 5 €, incluyendo otras dos ejecuciones directas. No es factura observada.

El coordinador posterior audita el resultado y bloquea los pasos que necesitan calidad completa y catálogo empírico. Repetir la auditoría no reinicia controles ni cuotas. [Evidencia v2](../evidence/mistral-quality-controls-v2.json) · [Agente de evaluación](../evidence/evaluation-agent.json).

## Protocolo v3 y diagnóstico del truncamiento

El control CONTROL-05 de v2 terminó con `finish_reason=length`: 4096 tokens de salida, 4095 de razonamiento y sin valoración final utilizable. Las otras cinco llamadas terminaron normalmente. No se corrige ni repite esa llamada dentro de v2.

La variante v3 conserva los mismos doce controles, las 120 respuestas originales, el orden, la presentación por parejas, la rúbrica, el lector y los umbrales estrictos. Cambia exclusivamente el presupuesto técnico del evaluador: salida máxima 6144 y cota de entrada de 6500 bytes, incluidos 256 bytes de margen de sobrecarga. Todos los mensajes se verifican antes de cualquier envío. La configuración de los generadores y los límites ordinarios de la interfaz permanecen en 4096.

Se exige una nueva pasada completa y separada: seis llamadas de control y, solo si superan el umbral, sesenta de P1. Reserva máxima por llamada 0,049864 €; máximo adicional 3,291024 €. Con la reserva previa 1,603008 €, el máximo acumulado sería 4,894032 €, dentro del mismo tope de 5 €. No hay reinicio del contador ni devolución automática de reservas. Un resultado desconocido detiene el lote y conserva el marcador; los fallos completos no se repiten ni se combinan con jueces anteriores.

Mistral Large 4 siempre razona, incluso en `low`; no admite `none`, según la [documentación oficial de razonamiento](https://docs.mistral.ai/inference/conversations/reasoning), consultada el 1 de diciembre de 2026. La variante aumenta el espacio de salida, sin cambiar el esfuerzo ni bajar el umbral para favorecer el resultado. Los controles reutilizados siguen siendo desarrollo y no validación independiente. El resultado efectivo se registra a continuación.

### Resultado v3 y corrección objetiva de formato

Las seis llamadas v3 terminaron sin truncamiento. El juez produjo 9/9 en corrección y cobertura, 3/3 errores centrales y 3/3 abstenciones; falló instrucciones en un control: marcó como cumplida la exigencia de tres preguntas aunque la respuesta tenía dos pares completos. El resultado original permanece fallido, con 8/9 en instrucciones y cero valoraciones P1. Reserva acumulada: 1,902192 €.

La enmienda `mistral-open-quality-v3-format-v1` incorpora `quality_format.py`: solo en un formato reconocible, con un par pregunta/respuesta completo por línea y una instrucción exacta de cantidad, comprueba el número de pares. Una cantidad distinta prueba incumplimiento; una cantidad igual o una disposición no reconocida no certifican el cumplimiento y quedan a criterio del evaluador. No deduce la corrección del contenido. Las comprobaciones de palabras/JSON anteriores se mantienen.

Se reanalizan las seis respuestas completas guardadas, sin nuevas llamadas, sin editar categorías del juez y conservando la discrepancia y el hecho objetivo aplicado. El instrumento híbrido corregido alcanza 9/9 en C/Cob/I y 3/3 abstenciones sobre los mismos controles reutilizados. La corrección es posterior a observar el fallo y no constituye una nueva validación independiente. No se baja ningún umbral ni se presenta el juez original como aprobado.

Antes de la primera valoración P1 se congelan código, entradas y esta regla uniforme. Se aplicará a las 120 respuestas originales con el mismo orden y presentación v3. Solo se autorizan las sesenta llamadas todavía no realizadas; reserva máxima adicional 2,991840 €, máximo acumulado 4,894032 €. No se repiten los controles remotos ni se combinan notas de pasadas anteriores. El exportador `open_quality_profile.py` conserva el denominador de veinte casos por modelo/familia, dispersión, intervalos descriptivos y exposición previa; las celdas incompletas no pueblan calidad candidata y código, razonamiento, coste y emisiones permanecen desconocidos cuando falta su evaluación propia.

## Resultado de la pasada P1 enmendada

Se completaron las sesenta llamadas previstas una sola vez: 52 HTTP 200 y ocho lotes truncados conocidos. De 120 respuestas originales hay **103 valoraciones elegibles y 17 sin nota**: dieciséis por esos ocho lotes y una por cita de error no verificable en la respuesta. No quedan desenlaces de transporte desconocidos ni se repitieron lotes para obtener notas favorables. Los controles son las seis respuestas v3 ya guardadas, reanalizadas sin nuevas llamadas.

La reserva adicional de P1 fue 2,991840 €; la acumulada del proyecto quedó en **4,894032 € de 5 €**, sin factura observada. Las 99 reservas del proyecto incluyen controles, caracterización, uso directo y juez; no son 99 inferencias del núcleo. No se amplió el presupuesto ni se reiniciaron cuotas.

Las medias parciales se publican con sus denominadores, dispersión, exposición previa e intervalos descriptivos. Las ausencias pueden no ser aleatorias; no prueban calidad general ni se sustituyen por cero. Ninguna celda abierta tiene veinte notas completas y no se activa su calidad candidata. Código y razonamiento tienen evaluaciones propias separadas. [Resultado abierto](../evidence/p1-open-quality.json) · [Control v3 original fallido](../evidence/mistral-quality-controls-v3.json) · [Enmienda objetiva](../evidence/mistral-quality-amendment.json) · [Registro completo de 200 respuestas](../evidence/p1-quality-ledger.json).

## Pasada uniforme v4 para el cierre de P1

Antes de abrir P2/P3 se fija `p1_single_judge.py`: los doce controles reutilizados y las 120 respuestas abiertas originales se presentan individualmente. Se mantienen los textos, referencias, rúbrica, pesos, lector de estados y umbrales estrictos; el comprobador objetivo de formato se aplica a todos. Los controles reciben identificadores opacos. Se añade una indicación de copiar literalmente las citas de error, sin cambiar el criterio de corrección.

La variante responde a los ocho lotes v3 truncados y a una cita no verificable. Evalúa de nuevo **las 120 respuestas**, sin escoger solo las ausencias ni combinar puntuaciones de pasadas. El evaluador dispone de 16384 tokens y 240 segundos por intento, con dos solicitudes concurrentes. La aplicación ordinaria y los generadores experimentales conservan sus propios límites. Mistral Large 4 sigue en `low`, temperatura cero y región europea. La [documentación de razonamiento](https://docs.mistral.ai/inference/conversations/reasoning), la [referencia de chat](https://docs.mistral.ai/api/endpoint/chat) y la [ficha del modelo](https://docs.mistral.ai/models/mistral-large-4-0), consultadas el 1/12/2026, documentan esos parámetros y el vínculo entre salida y contexto.

Máximo: doce llamadas de control y, únicamente si pasan, 120 de valoración. Reserva conservadora de 0,111304 € por intento; cota adicional 14,692128 €. No es una tarifa de factura. El límite acumulado anterior de 5 € fue retirado por autorización expresa y el contador continúa intacto. Los diarios, respuestas con pensamiento omitido y marcadores individuales impiden repetir intentos; un desenlace desconocido detiene nuevos envíos y conserva las solicitudes ya iniciadas. Un fallo del control bloquea P1; no se repite selectivamente.

El plan, código, materiales y configuración se vinculan por hashes antes de la ejecución. Los resultados se registrarán sin anticipar éxito. Es desarrollo posterior a la exposición a P1 y regresión de ingeniería con controles reutilizados, no validación independiente ni humana. La pasada no genera nuevas respuestas P1 ni abre P2/P3.

### Alineación de citas y metadatos auxiliares

Durante la pasada v4 se observó una cita rechazada por omitir los delimitadores de negrita que rodeaban una palabra del original. La enmienda separada `quote_evidence.py` procesa las 132 respuestas guardadas, incluidos los controles. Mantiene el resultado estricto y solo recupera una cita cuando coincide de forma única después de eliminar pares `**texto**` de una sola línea, fuera de fragmentos de código. Vincula la coincidencia a posiciones y a una subcadena literal del original. No normaliza espacios, cifras ni palabras; una cita inventada o ambigua sigue sin nota.

Los textos originales, las respuestas del juez, sus categorías y las dimensiones numéricas permanecen intactos. Se conserva la cita recibida junto al tramo recuperado y el motivo del rechazo original. No hay nuevas llamadas ni combinación de jueces. Los controles deben seguir superando exactamente los umbrales anteriores. Es una corrección de alineación posterior a observar el fallo, no una validación independiente. El registro conjunto solo puede seleccionarse si las 200 notas resultan elegibles; si no, conserva las ausencias.

También se observó una explicación auxiliar `why.fmt`, fuera de las claves previstas. La misma enmienda conserva por separado las claves adicionales de `why` cuyo valor sea una cadena de hasta 1024 caracteres, sin convertirlas en criterios ni evidencias obligatorias. Después valida íntegramente el esquema original de categorías y puntuaciones. No recupera errores de identidad, puntuaciones fuera de rango, referencias inutilizables, citas inventadas ni explicaciones de claridad ausentes. La regla se aplica a todos los controles y originales; el rechazo estricto y el JSON recibido permanecen en el diario. Protocolo derivado: `mistral-open-quality-v4-evidence-alignment-v1`.

### Recuperación operativa del HTTP 520

La pasada se detuvo tras 105 intentos P1: 104 respuestas HTTP 200 y un HTTP 520 en P1-102, sin cuerpo ni valoración recibida y con desenlace de error conocido. Los quince casos restantes nunca se enviaron. El diario original y su reserva permanecen intactos. Se fija una enmienda operativa separada, `p1_transport_recovery.py`, antes de continuar: exactamente una nueva llamada para P1-102 y las quince no intentadas, conservando payloads, modelo, parámetros, lector, rúbrica y controles. Máximo de dieciséis llamadas y 1,780864 € de reserva adicional. No se repiten respuestas recibidas, ni siquiera las rechazadas por formato; no se escoge la mejor nota. No se autoriza otra recuperación.

Los planes y ambos diarios quedan vinculados por hashes. El exportador exige las 120 identidades únicas, distingue 121 intentos P1 de 120 respuestas previstas y conserva el fallo original. La recuperación es posterior a observar el incidente y se declara como limitación operativa; no aporta validación independiente ni nuevas generaciones locales.

## Resultado vigente del cierre de calidad

La recuperación completó sus dieciséis llamadas: 120 respuestas únicas de valoración en 121 intentos P1, con el HTTP 520 original conservado. El instrumento estricto produjo 118 notas y dos rechazos; la alineación uniforme recuperó una cita afectada por negritas y una nota auxiliar `why.fmt`. Resultado derivado: **120/120 notas abiertas**, veinte por modelo/familia, sin imputaciones ni selección entre respuestas recibidas. La media conjunta descriptiva es 0,869583 y se identifican 17 errores críticos sobre 120 valoradas; no es un ranking global ni calidad calibrada frente a personas.

Junto con código 40/40 y razonamiento 40/40 mediante la enmienda R17 declarada, el registro de P1 reúne **200 notas y cero ausencias**. El perfil seleccionado vincula fuentes y derivados por hashes. No activa el catálogo ni libera P2/P3: costes defendibles, catálogo empírico y congelación final siguen pendientes. [Registro vigente](../evidence/p1-quality-ledger.json) · [Valoración abierta](../evidence/p1-open-quality.json) · [Controles estrictos v4](../evidence/mistral-quality-controls-v4.json).

Reserva acumulada Mistral al corte: **19,74604 €**, sin tope acumulado configurado y con factura desconocida. Los doce controles y 121 intentos de valoración son 133 llamadas adicionales al contador previo; no son generaciones del núcleo experimental. Los originales, las reservas del fallo y todas las versiones metodológicas necesarias se conservan.
