# Compromisos de la memoria y cierre al 7 de diciembre de 2026

Fuente vigente: TFM actualizado, SHA-256 `ad8e6b8df4b59cab99f584180e26d5c76bc4ab452b3fe72dd8482759a4cacead`. La matriz resume compromisos y estados; las notas históricas conservan el contexto de cada incremento.
Las descripciones se conservan de la memoria. El estado es una revisión técnica; no una aprobación del director ni una validación de los autores.

| ID | Compromiso de la memoria | Estado técnico | Evidencia o carencia |
| --- | --- | --- | --- |
| CA-01 | Bloqueo de remotos restringidos y sin autorización en todos los perfiles. — Probado funcionalmente; captura de red pendiente. | Política probada; captura global pendiente | 864/864 aplicaciones correctas; no es exhaustividad del detector |
| CA-02 | Persistencia de decisión sin contenido, con exclusiones y puntuaciones. — Probado en base temporal; esquema ampliado pendiente. | Persistencia probada; revisión del esquema pendiente | test_router.py |
| CA-03 | Diez repeticiones con mismo destino y score; ignorar UUID y fecha. — Determinismo del decisor probado ignorando identificadores y tiempos; no implica texto generado idéntico. | Decisor probado; no incluye agente ni texto generado | test_router.py; evaluation/benchmark_overhead.py |
| CA-04 | Abstención por presupuesto y calidad, sin invocar proveedor. — Presupuesto, calidad y ausencia de métricas probados con datos de ensayo; no calibran perfiles. | Probado con métricas de ensayo | test_router.py; test_agent.py |
| CA-05 | Bloqueo o fallo del proveedor registrado sin texto. — Fallos, reintentos y alternativa admisible probados con transporte simulado; campaña real de fallos pendiente. | Simulación probada; campaña de fallos reales pendiente | test_execution.py; test_external.py |
| CA-06 | Modelo, exclusiones, privacidad y perfil coinciden con la traza; ninguna afirmación añadida. — Lista de comprobación definida; revisión sistemática pendiente. | Pendiente de auditoría de fidelidad | src/main.js; explicación asociada a traza |
| CA-07 | Medir sobrecarga con alcance y denominadores. — Pendiente. | Medición ejecutada con alcance definido | 1000 pares; evaluation/benchmark_overhead.py |
| CA-08 | Flujo con ambos locales y conexión pública remota controlada; bloqueo de destinos no admisibles. — Llamadas locales reales y captura Groq acreditadas; privacidad integral y catálogo operativo empírico pendientes. | Ejecución local y Groq acreditadas; catálogo empírico pendiente | Verificaciones locales; capturas históricas conservadas en el corte anterior |
| RF-01 | Recibir solicitud, familia declarada, perfil y confidencialidad. — Núcleo — OE4 | Implementado; revisión de interfaz parcial | router.py; app.py; test_router.py |
| RF-02 | Analizar localmente sensibilidad por reglas y estimar longitud; conservar tarea declarada. — Núcleo — OE3, OE4 | Implementado; detector imperfecto | privacy.py; test_privacy.py; desarrollo v3: 0 FN/20 sensibles conocidos, 4 FP; no valida clases no cubiertas |
| RF-03 | Clasificación avanzada y reclasificación con incertidumbre. — Ampliación — OE3 | Analista y coordinador locales implementados; validación independiente pendiente | agent.py; test_agent.py; evaluation/verify_agent.py |
| RF-04 | Consultar catálogo versionado y declarar origen sintético o empírico. — Núcleo — OE2, OE4 | Implementado | catalogue.py; test_catalogue.py |
| RF-05 | Cargar calidad empírica por modelo y familia, con tamaño y evidencia. — Núcleo pendiente — OE2 | Carga implementada; calidad empírica sin consolidar | catalogue.py; P1 con 100 enunciados; 200 resultados P1; pruebas de código ejecutadas; Q_IA pendiente |
| RF-06 | Distinguir coste marginal y completo con supuestos documentados. — Núcleo pendiente — OE2 | Contabilidad integrada en ejecución; supuestos privados de tarifa y compra registrados; energía AC y amortización pendientes | resources.py; costing.py; test_resources.py; test_costing.py |
| RF-07 | Excluir destinos prohibidos antes de ordenar; registrar motivos. — Núcleo — OE3 | Política probada; detector y red integral pendientes | privacy.py; router.py; test_external.py |
| RF-08 | Registrar energía/emisiones o no estimable; no imputar cero. — Núcleo pendiente — OE2 | Sensor SoC operativo contrastado; cobertura aceptada en ambos bloques; energía AC y emisiones pendientes | energy.py; evaluation/evidence/energy-sustained.json; AC y emisiones desconocidas como null |
| RF-09 | Aplicar restricciones, WSM y desempate estable. — Núcleo — OE4, OE7 | Implementado y probado | router.py; test_router.py |
| RF-10 | Ejecutar destino local y registrar estado; validar vacíos, truncación y formato. — Núcleo implementado; recuperación programada — OE4 | Implementado; ejecución real local acreditada | execution.py; test_execution.py; verificación local |
| RF-11 | Abstenerse con conjunto vacío sin relajar restricciones. — Núcleo — OE4 | Implementado y probado | test_router.py; test_agent.py |
| RF-12 | Mostrar justificación basada en campos de la traza. — Núcleo — OE3 | Implementado; auditoría sistemática pendiente | src/main.js; traza estructurada |
| RF-13 | Guardar decisión y métricas sin prompt ni respuesta. — Núcleo — OE3, OE4 | Implementado y probado | app.py; test_router.py; test_agent.py |
| RF-14 | Comparar WSM, B1 y B2 sobre matriz congelada. — Núcleo pendiente — OE6 | Pendiente de matriz congelada y perfiles válidos | P2/P3 redactados y registrados por hash, sin ejecutar |
| RF-15 | Ofrecer interfaz de solicitud, selección, ejecución y consulta. — Núcleo — OE8 | Implementado; comprobación parcial de interfaz | index.html; src/main.js |
| RF-16 | Medir la sobrecarga del grafo frente a las mismas funciones directas. — Núcleo pendiente — OE6 | Medido en catálogo de demostración | evaluation/benchmark_overhead.py; 1000 pares, igualdad comprobada |
| RF-17 | AHP/TOPSIS y autonomía avanzada; adaptador externo disponible con evaluación pendiente. — Ampliación — OE7 | Adaptador externo implementado; AHP/TOPSIS y evaluación pendientes | external.py; test_external.py; test_groq.py |
| RNF-01 | Rendimiento — Objetivo: mediana de sobrecarga <3 s y p95 <6 s; medir antes de afirmar cumplimiento. | Medido solo para sobrecarga del decisor | 1000 pares: mediana 0,396 ms, p95 0,416 ms; excluye agente |
| RNF-02 | Ejecución — Política local: 90 s por intento y 180 s de pared; reintento acotado. HTTP cancelado no garantiza cancelación de inferencia. | Políticas probadas; cancelación física no acreditada | test_execution.py; test_agent.py |
| RNF-03 | Reproducibilidad — Misma entrada y versiones: mismo destino y puntuaciones. UUID, fecha y texto generado pueden cambiar. | Decisor estable; agente no garantizado determinista | test_router.py; comparación de 1000 pares |
| RNF-04 | Extensibilidad — Añadir criterio exige sentido, unidad, normalización, peso, ausencia y servicio; el prototipo puede requerir adaptar código. | Revisión pendiente | Sin evidencia suficiente para cerrar |
| RNF-05 | Pruebas — Batería de privacidad, abstención, empates, ausencias, proveedor y trazabilidad. | 290 pruebas superadas; cobertura Python 86,24 % líneas y 71,15 % ramas | 161 aplicación/utilidades + 129 materiales/evaluación; [CI 16298df satisfactoria](https://github.com/maite828/genai-model-selector/actions/runs/46545382928) |
| RNF-06 | Portabilidad — macOS documentado; Docker solo para código generado. Instalación limpia y otros sistemas pendientes. | macOS comprobado; instalación limpia y pruebas simuladas en Linux superadas; inferencia Linux pendiente | requirements.lock; package-lock.json |
| RNF-07 | Interfaz — Comprobar flujos y legibilidad; SUS opcional. | Flujos principales comprobados en navegador; revisión exhaustiva y SUS pendientes | Selección, abstención, generación local con recuperación, privacidad, historial y descarga JSON: [evidencia](../evaluation/evidence/interface-acceptance.json) |
| RNF-08 | Observabilidad — Tiempos por nodo, selección e intentos implementados; estudio comparado de sobrecarga pendiente. | Tiempos implementados y sobrecarga medida | router.py; execution.py; resources.py |
| RP-01 | Procesamiento local previo. El analizador, los mensajes entre componentes y la generación de explicaciones se ejecutarán localmente. Ningún contenido de la solicitud saldrá del entorno local antes de que se haya determinado la admisibilidad del destino. | Implementado localmente; inspección global pendiente | agent.py; evaluation/verify_agent.py |
| RP-02 | Política de destinos. Las solicitudes sensibles o de clasificación incierta solo podrán procesarse en destinos locales. Una etiqueta explícita de confidencialidad prevalecerá sobre el resultado del detector. | Restricciones explícitas probadas; validación independiente del detector pendiente | test_privacy.py; evaluation/privacy/ |
| RP-03 | Instrucciones como datos. Las instrucciones incluidas en el texto de la solicitud no podrán modificar políticas, perfiles ni destinos. | Política fuera del control del modelo; pruebas simuladas y exploratorias | test_agent.py; verificación local |
| RP-04 | Telemetría. La configuración de selección fija LANGSMITH_TRACING=false y LANGCHAIN_TRACING_V2=false. La interfaz sirve recursos locales y las llamadas HTTP a Ollama usan trust_env=False. Estas medidas están implementadas, pero la inspección completa de conexiones salientes y bibliotecas durante una generación permanece pendiente. | Telemetría desactivada; auditoría limitada al proceso Python | router.py; evaluation/verify_agent.py |
| RP-05 | Datos de prueba. El experimento utilizará exclusivamente datos personales ficticios, y los casos sintéticos se almacenarán separados de las fuentes públicas. | Particiones redactadas; independencia semántica provisional | evaluation/privacy/cases.json; evaluation/experiment/ |
| RP-06 | Verificación. Las pruebas de privacidad inspeccionarán las conexiones de red salientes y no solo la etiqueta del destino final. | Auditoría de destinos Python implementada; captura global pendiente | evaluation/verify_agent.py; no cubre proceso Ollama |
| RT-01 | Contenido de la traza. La versión actual conserva identificador, fecha, versión y hash del catálogo, criterios activos, restricciones sin texto, análisis, candidatos y exclusiones, límites, pesos, selección, tiempos por fase e intentos. La ejecución añade política, estado, digest local, tokens y latencia disponibles. Energía y emisiones no medidas quedan null. Versiones separadas de política de privacidad y perfil y estimaciones completas de incertidumbre permanecen como requisitos de ampliación. | Traza ampliada; incertidumbre cuantitativa pendiente | agent.py; privacy.py; app.py; execution.py |
| RT-02 | Minimización. La traza ordinaria no almacena el prompt ni el texto generado. La versión actual tampoco guarda un hash del contenido. Las respuestas experimentales se conservan por separado, en archivos locales excluidos de Git, junto con casos ficticios y sus metadatos. | Pruebas de minimización superadas | test_agent.py; test_router.py; evidencia experimental privada |
| RT-03 | Acceso y retención. La base de trazas es local. Antes de publicar cualquier traza se revisarán campos, combinaciones de atributos, identificadores, rutas y fechas para evitar inferencias sobre personas o sesiones. La ausencia del texto completo no equivale a anonimización. Los artefactos locales de evaluación no se publican automáticamente. | Base local y exclusión Git; política de retención por cerrar | app.py; .gitignore |
| RT-04 | Fidelidad de la explicación. Toda afirmación de la justificación deberá corresponder a un campo de la traza. | Justificación estructurada; revisión sistemática pendiente | src/main.js |


## Cierre vigente

Materiales: P1 100, P2 25 y P3 75. Configuración técnica de los dos generadores fijada; 200 asignaciones P1 capturadas; consolidación de calidad pendiente. P2/P3 completos permanecen en `data/` fuera de Git. Capturador P1 implementado y probado con dos controles locales; evaluación objetiva/asistida completa, validación de grupos provisionales, catálogo empírico, normalización P2, comparadores y evaluación final pendientes. El núcleo sigue en 430 inferencias previstas.

[Plan detallado](../evaluation/closure/plan.json) · [Configuración P1](../evaluation/experiment/CONFIGURATION.md) · [Custodia P2/P3](../evaluation/experiment/PARTITIONS.md).

## Material histórico retirado

Los pilotos, agentes de respuesta experimentales, comparaciones y notas acumuladas se retiraron del árbol actual sin alterar el historial. El corte anterior completo es [e78942b](https://github.com/maite828/genai-model-selector/tree/e78942b704a097539db4e73d86370bcd7367935e). Los estados históricos se consultan en ese corte; no equivalen a resultados finales. Las tres fuentes mínimas utilizadas para comprobar procedencia y exclusiones se conservan en `evaluation/experiment/sources/`. Las respuestas privadas y los documentos locales no se han borrado.

Revisión técnica de materiales (30/11): rúbrica común v3, seis sustituciones en P2/P3 por proximidad de fuente/mecanismo y registro provisional de 194 grupos para 200 casos. Los 41 objetos JSON de referencia pueden alcanzar cobertura completa sin pasos ocultos. Se añadieron 40 referencias de razonamiento contrastadas con cálculos separados (40 coincidencias) y cuatro barreras de captura verificadas sin instanciar HTTP. Las fichas anteriores para autores se retiran del proceso vigente; sus comprobaciones se conservan como evidencia asistida. El método vigente sustituye revisiones personales por comprobaciones objetivas y Q_IA; no afirma acuerdo humano ni aprobación académica. En aquel corte aún no había captura formal. Las versiones anteriores se retiran del árbol actual; la evidencia vigente es [materials-review.json](../evaluation/evidence/materials-review.json).

Método vigente: [objetivo e IA](../evaluation/experiment/METHOD.md). Control del juez local: 18 salidas válidas, 12/12 clases correctas y 5/6 repeticiones estables, con el fallo conservado. No equivale a validación humana. El registro técnico permite preparar la captura sin suplantar a los autores.

Captura P1 vigente (30/11): 200/200 asignaciones locales P1 con resultado; 200 completadas técnicamente, 0 inválidas y 0 truncadas. Un intento por asignación; sin llamadas remotas ni apertura de resultados P2/P3. Pruebas de código ejecutadas; consolidación de Q_IA pendiente. Se publican recuentos, tiempos, alcance de memoria y hashes en [p1-capture.json](../evaluation/evidence/p1-capture.json); los originales permanecen fuera de Git. Sin medición energética asociada a este lote, energía, emisiones y coste completo quedan desconocidos.

Diagnóstico del lote: 42/42 objetos JSON válidos, pero solo 4/42 coinciden en todos los valores de referencia (2/21 por generador). La inspección puntual confirma desacuerdos numéricos; no se atribuyen todos a diferencias de redacción ni se usan como Q global. Los resultados se conservan y cualquier intervención se evaluará por separado.

Correcciones posteriores: código P1 probado en aislamiento (Llama 106/121 fixtures, 16/20 funciones completas; Qwen 120/121, 19/20). Los diagnósticos locales de razonamiento no alcanzaron sus umbrales. Groq coincide en seis controles sintéticos, sin validación independiente ni cambio del catálogo. Véanse [code-checks.json](../evaluation/evidence/code-checks.json), [reasoning-corrections.json](../evaluation/evidence/reasoning-corrections.json) y [CORRECTIONS.md](../evaluation/experiment/CORRECTIONS.md).

## Evidencia del 30 de noviembre

P1 conserva 200 respuestas locales originales. Las cuarenta funciones se probaron y se inspeccionaron con asistencia de IA: seis incumplimientos, una duda y 33 sin incidencia adicional identificada. La primera valoración local de 120 respuestas abiertas produjo 51 notas elegibles. Las revisiones posteriores del evaluador y sus fallos se conservan: el piloto remoto tiene 29 notas en 75 respuestas intentadas; no se mezclan protocolos ni se promueven esas notas al catálogo. El último control perdió su cuerpo por una excepción del lector; se declara sin nota y sin repetición. La consolidación de calidad, costes, perfiles y P2/P3 sigue pendiente.

Mistral Large 4 está integrado con reasoning_effort=low, salida máxima 4096 y endpoint europeo. Una llamada ficticia pública terminó correctamente: 57 tokens de entrada, 52 de salida, de ellos 43 de razonamiento y 9 visibles derivados. Presupuesto total autorizado: 5 €; reserva del control 0,048576 € y acumulada del proyecto 1,020096 € tras P1, coste facturado desconocido. Groq mantiene su perfil Free y presupuesto 0 €. El catálogo activo sigue siendo de demostración; esta prueba no lo valida.

[Calidad y fallos conservados](../evaluation/evidence/p1-quality-development.json) · [Contratos](../evaluation/evidence/code-contract-audit.json) · [Cobertura](../evaluation/evidence/python-coverage.json) · [Mistral](../evaluation/evidence/mistral-connection.json).

## Caracterización Mistral

Caracterización Mistral P1 completada: veinte solicitudes públicas originales de razonamiento, veinte respuestas sin truncar y 19/20 coincidencias JSON tipadas. En esas mismas solicitudes locales originales: Llama 1/20 y Qwen 1/20. La única discrepancia Mistral es la representación de una hora, numérica frente a la cadena de referencia; el contrato original era ambiguo. La observación posterior no cambia el 19/20. Salida remota máxima 4096, incluido razonamiento, frente a 512 locales; contraste descriptivo, sin afirmar superioridad a igual cómputo ni calidad general.

Reserva tras aquel lote 1,020096 € de 5 €, con factura, energía y emisiones desconocidas. [Veinte resultados y procedencia](../evaluation/evidence/mistral-reasoning.json). La CI del capturador [8b20f17](https://github.com/maite828/genai-model-selector/actions/runs/46480189557) superó 233 pruebas. Las métricas empíricas completas de calidad y coste siguen pendientes antes de construir el catálogo.

## Candidato local Qwen3

Qwen3 8B Q4_K_M registró veinte intentos en los casos P1 originales de razonamiento: 19 completados técnicamente, 0 truncados y 17/20 coincidencias JSON tipadas. Los originales Llama y Qwen2.5 conservan 1/20 cada uno; Mistral, 19/20. La mediana local fue 64.146 s y Ollama informó 6.18 GB de asignación cargada, sin medir RAM física residente o disponible. Cambian arquitectura, muestreo, contexto y límite de salida: es un contraste exploratorio, sin Q_IA consolidada, igualdad de cómputo ni adopción automática.

[Evidencia y controles separados](../evaluation/evidence/qwen3-reasoning.json) · [Protocolo](../evaluation/experiment/QWEN3.md). Veinte intentos adicionales, dos controles; núcleo original de 430 intacto. CI 16298df satisfactoria con 290 pruebas; calidad consolidada, catálogo empírico, costes y P2/P3 siguen pendientes.

Revisión en navegador real: selección, abstención por presupuesto, exclusión remota con datos sensibles, historial y descarga JSON comprobados. Se corrigió el servidor antiguo mediante reinicio. Una generación truncada Llama activó Qwen2.5 local y terminó correctamente. [Evidencia de interfaz](../evaluation/evidence/interface-acceptance.json). No es una auditoría exhaustiva ni valida el catálogo sintético.

## Correcciones de privacidad y cierre del evaluador

La política v3 detecta domicilio, ingresos, correo ofuscado y claves Mistral. En los 36 casos conocidos: 20 TP, 4 FP, 12 TN, 0 FN; se conservan los resultados v2. Es regresión de desarrollo, no validación independiente. La afiliación sindical sin otra señal sigue sin cubrirse. Se verificó el bloqueo de un ingreso ficticio desde la interfaz, con etiqueta pública y permiso remoto. [Evidencia](../evaluation/evidence/privacy-development-v3.json).

El control de Mistral como evaluador falló: tres llamadas, dos truncadas, cuatro de nueve controles ordinarios elegibles y cero respuestas P1 puntuadas. No se repite selectivamente ni se mezclan notas. Reserva tras esos controles 1,165824 € de 5 €, factura desconocida. [Control y límites](../evaluation/evidence/mistral-quality-controls.json). Calidad consolidada, catálogo, coste defendible y P2/P3 siguen pendientes.

## Ejecución directa de los ocho modelos

En la interfaz, abrir **Ejecución directa**, elegir proveedor y modelo, escribir la solicitud y pulsar **Ejecutar modelo elegido**. Para remotos, marcar datos **Públicos** y autorizar el envío. El servidor aplica además las reglas locales de privacidad.

Disponibles en este equipo: Qwen3 8B, Gemma3, Llama3.2, Mistral local, Qwen2.5 y Llama3.1; remotos GPT-OSS 120B en Groq Free y Mistral Large 4. La lista local se obtiene de Ollama. Los perfiles remotos privados se leen por proveedor, sin cambiar el perfil WSM. No se descargan modelos ni se reinician cuotas o presupuestos.

Ocho controles literales completados: seis locales por API y dos remotos desde el navegador. Un ejemplo ficticio de ingresos fue bloqueado antes del envío remoto. Historial y descarga conservan metadatos; editar el formulario retira el resultado anterior. Son pruebas de integración ajenas a P1/P2/P3 y no acreditan calidad ni activan el catálogo empírico. Reserva Mistral tras esos controles directos: **1,214400 € de 5 €**, factura desconocida. Groq mantiene presupuesto 0 €. [Evidencia](../evaluation/evidence/direct-execution.json).

## Automatización con agentes

**Selección y ejecución:** el botón «Analizar, seleccionar y ejecutar» delega en un analista y un coordinador locales sobre Qwen2.5, con contextos separados. El modelo elige herramientas; los servicios conservan WSM, restricciones y ejecución acotada. El modo empírico excluye métricas ausentes. Para probar el flujo actual hay que activar expresamente la demostración local, que solo usa los dos perfiles sintéticos disponibles. Los otros seis destinos se inspeccionan y quedan excluidos por falta de métricas o vinculación. No se asignan puntuaciones ficticias para incorporarlos.

Tres controles reales: una petición de aclaración, una abstención empírica y un flujo local completo de código en 35,438 s. La respuesta incluyó Markdown; solo se comprobó formato de texto y terminación, sin certificar corrección semántica. La traza omite solicitud, respuesta y razonamiento libre. Un identificador persistente bloquea repetir el mismo envío.

**Evaluación:** la vista «Evaluación» ofrece un coordinador local que verifica las particiones por hash, recalcula las 200 respuestas P1 originales y coordina controles de calidad. La valoración remota requiere la opción expresa de presupuesto y conserva el tope compartido de 5 €. Mistral v2 usó seis llamadas de dos controles: cinco completas, una truncada, ocho de nueve casos ordinarios elegibles y dos de tres abstenciones requeridas. El umbral falló: cero valoraciones P1. Un recorrido posterior confirmó bloqueos sin llamadas de pago.

La captura P2/P3 está implementada por lotes de hasta diez asignaciones, con protocolo derivado explícito, fuentes congeladas en Git, recibos de calidad/coste y diarios que impiden repetir intentos. P3 exige completar P2 y congelar su ajuste. Las rutas autorizadas se probaron con ejecución simulada; la comprobación real se detuvo antes de abrir P3 porque falta el protocolo final. No hay resultados P2/P3 ni comparación final.

Reserva acumulada al corte: **1,603008 € de 5 €**, con factura desconocida. Incluye seis nuevos controles del juez y otras dos ejecuciones directas registradas desde el corte anterior. Los agentes no convierten los controles fallidos en calidad válida ni activan el catálogo.

[Evidencia del flujo](../evaluation/evidence/agent-workflow.json) · [Coordinador de evaluación](../evaluation/evidence/evaluation-agent.json) · [Controles Mistral v2](../evaluation/evidence/mistral-quality-controls-v2.json).
