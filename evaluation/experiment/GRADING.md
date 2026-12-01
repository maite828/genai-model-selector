# Valoración de P1 y comprobaciones previas

Las respuestas originales de P1, la rúbrica v3 y sus pesos no se modifican. Los archivos privados de trabajo están bajo `data/experiment/`, excluidos de Git. No se puntúan solicitudes P2/P3 ni se reparan respuestas para elevar su nota.

## Respuestas abiertas

`grade_open.py` prepara 120 paquetes de conocimiento, resumen y redacción. Los identificadores aleatorios y la correspondencia privada separan la entrada del juez de los nombres y métricas de los generadores. El orden se fija con semilla 4203. Cada paquete conserva el hash de la respuesta original y los anclajes de referencia publicados. El juez recibe datos ficticios, no los nombres de Maite o Arturo como evaluadores.

La primera versión conserva Gemma 3, su digest y las opciones de los controles previos: contexto 4096, salida máxima 512, temperatura 0 y semilla 42. Exige dictamen completo, esquema válido, contexto suficiente, ausencia de incertidumbre, evidencia para dimensiones reducidas y coherencia con el límite de palabras y la cobertura JSON. Las notas no elegibles permanecen `null`, con el dictamen original y el motivo. No hay reintentos selectivos. El diario, el marcador persistente y el bloqueo global impiden repetir un intento de resultado desconocido.

Durante la primera valoración se observó una frecuencia elevada de incertidumbre. `grade_open_v2.py` define una revisión del instrumento, identificada como cambio posterior a la captura. Separa la evidencia de cada dimensión y obtiene cobertura e instrucciones a partir de tres anclajes y dos comprobaciones. El preprocesamiento cuenta palabras, identifica la comprobación explícita correspondiente y verifica estructura JSON cuando procede. Conserva literalmente enunciado y respuesta; no corrige contenido, valores ni formato.

La revisión exige **21 controles sintéticos nuevos antes de volver a valorar P1**: tres escenarios, seis variantes por escenario (fiel, contradicción, omisión, formato, repetición y paráfrasis) y tres referencias contradictorias para comprobar abstención. Las etiquetas no se envían al juez. El umbral fijado antes de ejecutar exige al menos 17/18 casos ordinarios elegibles, 17/18 coincidencias en cada dimensión de corrección, cobertura e instrucciones, claridad dentro del intervalo previsto en 17/18, los tres errores centrales detectados y al menos dos abstenciones ante referencias ambiguas. La claridad solo se contrasta en un intervalo amplio: no se afirma validación de su escala ordinal.

Si el instrumento no supera esos controles, se bloquea la segunda valoración de P1. Si los supera, se aplica una única pasada nueva a **las 120 respuestas**, con el mismo orden, y se conserva íntegra la primera versión. No se eligen filas para mejorar un modelo ni se sustituye su respuesta. Esta revisión del evaluador no cambia la política de generación. Su origen posterior a la primera valoración debe figurar en la memoria; tampoco prueba equivalencia con personas.

## Código

`code_checks.py` ejecutó los cuarenta originales únicamente en el contenedor restringido. Los 121 fixtures por generador y sus resultados no cambian. `contract_audit.py` conserva una inspección adicional de contratos realizada por el asistente Codex: no es revisión humana, independiente ni ciega, y declara exposición previa a resultados agregados y algunos fallos. Verifica respuestas, contratos y fixtures frente a sus fuentes, además de los hashes.

La inspección detecta un incumplimiento de identidad de lista que no reducía el recuento original de fixtures, conserva los fallos ya observados y deja una duda sobre enteros grandes y coma flotante. No ejecuta código de los modelos ni añade fixtures al denominador original. Este componente no asigna la nota completa de cuatro dimensiones del código.

## Alternativa externa tras los controles locales no superados

La revisión local obtuvo 0/18 coincidencias exactas en corrección, 12/18 en cobertura y 9/18 en instrucciones; no detectó ninguno de los tres errores centrales ni se abstuvo en las tres referencias contradictorias. Por ello no volvió a puntuar P1. El resultado y su diario se conservan: no se invierte la escala ni se ajusta la nota para hacerla pasar.

`groq_judge.py` prepara un flujo experimental separado para material **público y sintético** de P1. Usa GPT-OSS-120B mediante la cuenta Groq Free ya confirmada, con temperatura 0, razonamiento low, máximo 2048 tokens de salida y JSON compacto por lote. No modifica el `allow_remote=false` original de las solicitudes de generación ni el catálogo del selector. El plan declara este uso externo del evaluador, posterior al fallo local; no se presenta como un procedimiento fijado antes de capturar P1.

El presupuesto sigue en 0 €, con la misma caducidad de confirmación Free, el mismo contador y límites de 20 intentos/día y 100 totales. Se comprueba capacidad para trece llamadas antes de comenzar. Un intervalo propio de 62 segundos es más conservador que el mínimo compartido de 30. La configuración operativa no se modifica; los techos experimentales de entrada/salida quedan en el plan. La disponibilidad Free y los límites de tokens dependen de la cuenta y del proveedor: [límites oficiales de Groq](https://console.groq.com/docs/rate-limits).

Primero se aplican los mismos 21 controles y umbrales en dos lotes (once y diez). Solo tras superarlos se puntúan las 120 respuestas, en once lotes, con el orden ciego original y una pasada uniforme. Los IDs se contrastan como conjuntos, sin emparejarlos por posición; duplicados, ausencias, truncamientos y fallos bloquean el proceso sin reintento selectivo. Una nota incierta sigue siendo desconocida. Se conservan respuestas del proveedor, usos de tokens y correspondencia local privada.

El juez remoto no evalúa respuestas suyas como generador en este P1. Adoptarlo después como modelo generador requeriría un evaluador que no se puntuara a sí mismo. La calibración sigue siendo pequeña y sintética; la evaluación por lotes puede tener efectos de posición, y el alias remoto no ofrece un digest local de pesos. No se afirma equivalencia con personas ni superioridad de modelos.

## Extracción factual y cálculo de la rúbrica

La primera alternativa Groq logró 18/18 en cobertura, detectó las tres contradicciones y se abstuvo en las tres referencias ambiguas, pero alcanzó 14/18 en corrección y 16/18 en instrucciones. Penalizó omisiones como errores factuales. No superó el umbral y no puntuó P1. Sus dos llamadas se conservan en el contador compartido.

`factual_judge.py` utiliza esos 21 controles como desarrollo del instrumento. Extrae hasta dos afirmaciones falsas con cita literal de la respuesta, gravedad y contraste con referencia. Una omisión no es una afirmación: sin errores extraídos, C=3; con error menor/relevante/central, C=2/1/0. Una cita que no existe en la respuesta impide asignar Q. Esta comprobación acredita atribución, no verdad: el contraste sigue siendo interpretativo de IA.

Cobertura sigue contando anclajes completos y correctos; JSON mantiene su regla estructural. Instrucciones se calcula con dos comprobaciones, dando prioridad a recuentos de palabras y formatos inequívocos verificables. Toda discrepancia entre los bits del juez y un hecho de formato calculado se registra. No se reescribe la respuesta. Claridad mantiene su valoración ordinal de IA y los pesos de Q no cambian.

Antes de P1 se congelan **once controles nuevos**, separados de los anteriores: tres escenarios nuevos de conocimiento, resumen y FAQ, con respuestas fieles, contradicciones y omisiones; una repetición y una referencia irresoluble. El umbral exige los diez casos ordinarios elegibles, 10/10 coincidencias en cada dimensión C/Cob/I, claridad en [2,3] en los diez, 3/3 errores centrales y abstención en el único ambiguo. Si falla cualquier criterio, P1 queda bloqueado. Este conjunto es pequeño y construido con asistencia de IA; no es validación humana ni externa.

Solo al superarlo se aplica una pasada uniforme a los 120 originales, en diez lotes de doce. La validación y esa pasada requieren once llamadas adicionales; junto con las dos anteriores, se conserva el máximo inicial de trece y no se elevan cuotas. No se cambian referencias, respuestas, pesos ni particiones finales. Se declara la revisión posterior del evaluador y se conservan todos los ensayos fallidos.

## Comprobación previa de la referencia

La extracción factual anterior obtuvo 10/10 en C, cobertura e instrucciones, y detectó los tres errores centrales. Falló la única referencia contradictoria: coincidencia parcial con una fuente se confundió con posibilidad de puntuar. El control no se supera y tampoco se abre P1 con esa versión.

`reference_judge.py` clasifica primero la referencia como utilizable, contradictoria o ausente. La aplicación deriva la incertidumbre de ese estado antes de valorar la respuesta; coincidir con una de dos fuentes incompatibles no produce Q. Las evidencias de dimensiones reducidas siguen siendo obligatorias; las dimensiones máximas no requieren texto repetitivo. Las citas y el formato objetivo mantienen sus verificaciones.

Se congela otro conjunto nuevo de doce controles: nueve ordinarios de tres escenarios (fiel/contradictorio/incompleto), dos referencias incompatibles de igual prioridad y una referencia ausente. Se exige 9/9 en C/Cob/I, nueve notas elegibles, claridad en [2,3] en las nueve, tres errores centrales detectados y tres abstenciones de referencia. Estos controles no son los utilizados para diseñar el cambio. Si se superan, la pasada uniforme P1 usa nueve lotes de hasta catorce; validación y P1 requieren diez llamadas. Sumadas a las tres anteriores, se conserva el máximo inicial de trece, dentro de las cuotas sin modificar. Si el proveedor devuelve truncamiento, error o formato inválido se conserva el fallo y se detiene el proceso sin repetir el lote.

Todo este desarrollo del instrumento es posterior a la captura. No altera las respuestas ni abre resultados P2/P3. La sucesión de controles nuevos es comprobación técnica de un evaluador diseñado con asistencia de IA; no constituye validación externa o humana ni un experimento confirmatorio sobre jueces.

## Estados explícitos de anclajes y comprobaciones

La variante de referencia previa consiguió 9/9 en C, 3/3 errores centrales y 3/3 abstenciones, pero solo 3/9 en cobertura y 8/9 en instrucciones. No puntuó P1. El diagnóstico mostró que mencionar datos se confundía con entregarlos correctos.

`anchored_judge.py` pide tres estados explícitos —correcto, ausente o incorrecto—, y dos estados de formato —cumple o incumple—. Solo «correcto» cuenta como anclaje cubierto. Una clasificación incorrecta sin evidencia factual citada impide asignar Q. Referencia, citas, hechos de formato, pesos y respuestas originales se conservan.

Se congelan otros doce controles nuevos con el mismo umbral estricto de nueve casos ordinarios y tres referencias no utilizables. No se reutilizan los anteriores como validación. Si se superan, la pasada uniforme utiliza ocho lotes de hasta quince respuestas, sin repeticiones. Esta validación y P1 requieren nueve llamadas; junto con las cuatro anteriores, se conserva el máximo inicial de trece y las cuotas compartidas. La dependencia del contexto de lote, el reducido conjunto sintético y el diseño iterativo continúan como limitaciones explícitas.

## Corrección del lector y evidencia derivada

El último lote devolvió los estados esperados en los doce controles. El lector lo rechazó porque exigía tres anclajes también a referencias no utilizables; el modelo había dejado esos anclajes vacíos. Además, omitió explicaciones repetitivas aunque los estados de anclajes y formato ya identificaban las dimensiones reducidas.

`grading_normalize.py` corrige esa restricción: una referencia no utilizable recibe Q **y dimensiones numéricas desconocidas**, sin fabricar tres anclajes ausentes ni ceros. Con referencia utilizable se siguen exigiendo tres estados de anclaje y dos de formato. La evidencia reducida de cobertura/instrucciones puede derivarse del estado explícito y del texto exacto del anclaje o comprobación publicados. Claridad reducida sigue requiriendo explicación propia y las citas falsas continúan impidiendo asignar Q. La respuesta original y las categorías del modelo no se modifican.

Se reanaliza **la misma respuesta bruta de los doce controles**, con hashes y el código corregido. No se presenta como una nueva validación independiente ni se repite la llamada. La corrección del lector se hizo después de ver ese formato y se declara como tal. El umbral de contenido permanece: nueve casos ordinarios elegibles, 9/9 en C/Cob/I, tres errores centrales y tres abstenciones. Solo al superarlo se abren las ocho llamadas P1, dentro de los trece intentos inicialmente disponibles. Todos los fallos y versiones del instrumento se conservan como desarrollo; P2/P3 no se han abierto.

La preparación de lotes detectó también que un lote supera el límite de 20 000 caracteres de una solicitud ordinaria de la aplicación, antes de registrar intento o llamar a la API. `grade_batches.py` usa un tipo experimental separado, exclusivamente público y con coste máximo cero. Mantiene el techo declarado del proveedor de 40 000 bytes y las cuotas originales; comprueba los ocho cuerpos completos por tamaño y hash antes de ejecutar. El límite de la aplicación sigue en 20 000. La presentación compacta elimina espacios JSON y descripciones redundantes del preprocesamiento; conserva literalmente enunciados, respuestas, referencias, recuentos y hechos de formato. Los controles originales tenían metadatos más extensos; no se afirma un estudio de sensibilidad a esta presentación.

El primer lote P1 respondió completo y con todos los IDs; el lector rechazó el conjunto porque una cita superaba 120 caracteres. `grade_records.py` conserva la cita completa y verifica toda ella contra la respuesta; amplía solo límites de metadatos hasta el tamaño acotado de la salida. No recorta ni inventa citas. La validación de registros se aísla: un registro inválido queda desconocido sin borrar los demás, y los IDs duplicados o faltantes siguen invalidando el lote. Se reanalizan los mismos controles y el primer lote, sin nueva llamada. Se documenta que esta corrección ocurrió después de ver los primeros quince dictámenes.

Los siete lotes restantes se ejecutan una sola vez con los mismos cuerpos previstos. Un fallo completo conocido conserva notas ausentes; puede seguir el siguiente lote previsto sin repetir el fallido. Un resultado de proveedor desconocido detiene la captura para recuperación. La primera llamada no se repite ni se cuenta dos veces. Se conservan los trece intentos máximos totales de esta fase (cinco controles remotos y ocho lotes P1) y las cuotas anteriores.

## Protocolo vigente de lotes pequeños

El piloto de quince respuestas y 2048 tokens se detuvo entre llamadas tras cinco lotes, con tres salidas truncadas. No se mezclan sus notas con el protocolo siguiente. Las respuestas locales de los generadores siguen siendo exactamente las mismas.

`quality_run.py` fija una nueva pasada uniforme de las 120 respuestas: quince lotes de ocho y máximo 4096 tokens de salida del juez. Este techo es exclusivo del evaluador experimental; la aplicación mantiene su límite anterior. Se vuelven a ejecutar los doce controles conocidos como regresión de ingeniería bajo el nuevo presupuesto de salida, con el mismo umbral estricto. No se denominan nuevos datos de validación independiente.

La ejecución usa las cuotas compartidas anteriores, sin elevarlas: si se agotan, conserva el diario y las asignaciones todavía no intentadas. Una continuación ejecuta solo esas asignaciones; nunca repite resultados fallidos o inciertos automáticamente. La pasada puede extenderse a más de un día UTC. Los informes parciales distinguen previstas, intentadas, valoradas y todavía no ejecutadas; no exportan un catálogo operativo.

## Agregación y uso

Se publican previstos, intentados, valorados, ausentes y motivos por modelo/familia y exposición previa. Q_IA conserva los pesos 0,50/0,25/0,15/0,10. Las proporciones de errores críticos usan su denominador explícito; un Q alto no los anula. Los intervalos descriptivos por grupos declarados usan 5000 remuestras y semilla 4204. No cubren sesgo del juez, dudas excluidas, dependencia no detectada ni generalización fuera de este P1 sintético.

El catálogo exportado es un **candidato para revisión**. Incluye tamaños efectivos de muestra y fuente de las estimaciones. Calidad no valorada, coste y emisiones siguen desconocidos. El candidato no reemplaza el catálogo activo de demostración ni permite una comparación final hasta cerrar costes, calidad restante, normalización y protocolo P2/P3.

Las versiones y diarios anteriores se conservan porque permiten auditar la revisión del instrumento. No son alternativas activas del catálogo ni versiones acumuladas del documento de entrega.

## Incidencia del control de regresión y conservación de respuestas

El primer control del protocolo de ocho respuestas falló por una excepción del lector al recibir una referencia ausente sin tres anclajes. La respuesta del proveedor no se había persistido antes de esa excepción y no se puede recuperar. Se conserva el intento consumido y un registro de recuperación que declara expresamente la pérdida; no se le atribuyen puntuaciones ni se repite. No se ejecutó ninguna respuesta P1 con esta pasada.

El lector comprueba ahora la presencia material de los tres anclajes antes de aceptar la valoración, aunque el modelo declare la referencia utilizable. Una referencia ausente produce dimensiones y Q desconocidas, con procedencia determinista declarada. El capturador persiste la respuesta del proveedor antes de puntuarla. Estas correcciones cuentan con pruebas de regresión, pero no convierten el control perdido en superado ni consolidan las notas parciales anteriores.

La incorporación posterior de Mistral amplía a 4096 el máximo configurable de salida de la aplicación. Los límites de los protocolos ya congelados no se modifican; el núcleo local P1 conserva 512 tokens. Los planes anteriores mantienen sus hashes y su código archivado.

## Componentes vigentes de código y razonamiento

La valoración actual del código está en `code_quality.py`: cuarenta inspecciones asistidas y 40/40 notas de cuatro ejes, con corrección vinculada a las pruebas originales. El sondeo de `contract_probe.py` es post hoc y resolvió la única duda anterior; no modifica los 121 fixtures por generador. El contrato de lista nueva y los tipos forman parte de la inspección, y Markdown incumple las comprobaciones publicadas aunque el código extraído pueda ejecutarse.

`reasoning_quality.py` conserva 40 inspecciones, 38 notas y dos desconocidas para R17. Corrección y claridad proceden de una inspección declarada de Codex; cobertura estructural e instrucciones tienen comprobaciones separadas. El procedimiento es posterior a la captura, con exposición a resultados anteriores y sin calibración humana. Los recuentos tipados originales siguen intactos.

La valoración abierta primaria del incremento usa `mistral_quality.py`, con protocolo y reanálisis de controles descritos en [MISTRAL_QUALITY.md](MISTRAL_QUALITY.md). `open_quality_profile.py` y `quality_ledger.py` exportan informes conservadores; todos los intentos, puntuaciones ausentes, fuentes y procedimientos permanecen separados. El catálogo de demostración no se reemplaza automáticamente.

## Resolución de la representación de R17

`reasoning_resolution.py` conserva el conflicto entre el enunciado que solicita números y la referencia que escribe la hora como cadena. El cálculo del hecho central es inequívoco: lunes 22:30 más cinco horas es martes 03:30. Las respuestas originales locales devuelven 22 y 17; ninguna expresa 03:30 en horas decimales ni HHMM. Por ello, su corrección puede valorarse como error central sin escoger una codificación favorable del día.

La enmienda acepta, solo para la entrega estructural de ese caso, representaciones no vacías en texto o números finitos para día/hora. Entregar un valor no lo convierte en correcto: cobertura e instrucciones estructurales se separan de C. La misma regla se aplica a ambos generadores y se reexportan las cuarenta respuestas con una versión nueva; las otras 38 anotaciones no cambian. Las respuestas, referencias originales y benchmark tipado permanecen intactos. Se documenta que la decisión es posterior a observar P1, sin revisión humana, ceguera ni aprobación académica atribuida.
