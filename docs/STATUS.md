# Compromisos de la memoria y cierre al 7 de diciembre de 2026

Fuente vigente: TFM actualizado, SHA-256 `0c491fd8c037a3c52d9da697e4d2d6a78b0bcc262af230089978d814b528bf8d`. La matriz resume compromisos y estados; los protocolos y el historial de Git conservan la procedencia.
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
| CA-08 | Flujo con ambos locales y conexión pública remota controlada; bloqueo de destinos no admisibles. — Llamadas locales reales y captura Groq acreditadas; privacidad integral y catálogo operativo empírico pendientes. | Ejecución local y Groq acreditadas; catálogo P1 operativo con coste estimado | Verificaciones locales; capturas históricas conservadas en el corte anterior |
| RF-01 | Recibir solicitud, familia declarada, perfil y confidencialidad. — Núcleo — OE4 | Implementado; revisión de interfaz parcial | router.py; app.py; test_router.py |
| RF-02 | Analizar localmente sensibilidad por reglas y estimar longitud; conservar tarea declarada. — Núcleo — OE3, OE4 | Implementado; detector imperfecto | privacy.py; test_privacy.py; desarrollo v3: 0 FN/20 sensibles conocidos, 4 FP; no valida clases no cubiertas |
| RF-03 | Clasificación avanzada y reclasificación con incertidumbre. — Ampliación — OE3 | Analista y coordinador locales implementados; validación independiente pendiente | agent.py; test_agent.py; evaluation/verify_agent.py |
| RF-04 | Consultar catálogo versionado y declarar origen sintético o empírico. — Núcleo — OE2, OE4 | Implementado | catalogue.py; test_catalogue.py |
| RF-05 | Cargar calidad empírica por modelo y familia, con tamaño y evidencia. — Núcleo — OE2 | Calidad P1 integrada con n, intervalos y digests; costes estimados activos | 200 originales valorados: código 40/40, razonamiento 40/40 y abiertas 120/120; procedencia y enmiendas declaradas |
| RF-06 | Distinguir coste marginal y completo con supuestos documentados. — Núcleo pendiente — OE2 | Contabilidad observada separada del modelo aproximado de electricidad y amortización; perfil estimado integrado; coste medido desconocido | costing.py; evaluation/experiment/COSTS.md; evaluation/evidence/local-cost-scenarios.json |
| RF-07 | Excluir destinos prohibidos antes de ordenar; registrar motivos. — Núcleo — OE3 | Política probada; detector y red integral pendientes | privacy.py; router.py; test_external.py |
| RF-08 | Registrar energía/emisiones o no estimable; no imputar cero. — Núcleo pendiente — OE2 | Sensor SoC operativo contrastado; cobertura aceptada en ambos bloques; energía AC y emisiones pendientes | energy.py; evaluation/evidence/energy-sustained.json; AC y emisiones desconocidas como null |
| RF-09 | Aplicar restricciones, WSM y desempate estable. — Núcleo — OE4, OE7 | Implementado y probado | router.py; test_router.py |
| RF-10 | Ejecutar destino local y registrar estado; validar vacíos, truncación y formato. — Núcleo implementado; recuperación programada — OE4 | Implementado; ejecución real local acreditada | execution.py; test_execution.py; verificación local |
| RF-11 | Abstenerse con conjunto vacío sin relajar restricciones. — Núcleo — OE4 | Implementado y probado | test_router.py; test_agent.py |
| RF-12 | Mostrar justificación basada en campos de la traza. — Núcleo — OE3 | Implementado; auditoría sistemática pendiente | src/main.js; traza estructurada |
| RF-13 | Guardar decisión y métricas sin prompt ni respuesta. — Núcleo — OE3, OE4 | Implementado y probado | app.py; test_router.py; test_agent.py |
| RF-14 | Comparar WSM, B1 y B2 sobre matriz congelada. — Núcleo pendiente — OE6 | Pendiente de matriz congelada y perfiles válidos | P2 capturada (50), valoración y ajuste pendientes; P3 sin ejecutar |
| RF-15 | Ofrecer interfaz de solicitud, selección, ejecución y consulta. — Núcleo — OE8 | Implementado; comprobación parcial de interfaz | index.html; src/main.js |
| RF-16 | Medir la sobrecarga del grafo frente a las mismas funciones directas. — Núcleo pendiente — OE6 | Medido en catálogo de demostración | evaluation/benchmark_overhead.py; 1000 pares, igualdad comprobada |
| RF-17 | AHP/TOPSIS y autonomía avanzada; adaptador externo disponible con evaluación pendiente. — Ampliación — OE7 | Adaptador externo implementado; AHP/TOPSIS y evaluación pendientes | external.py; test_external.py; test_groq.py |
| RNF-01 | Rendimiento — Objetivo: mediana de sobrecarga <3 s y p95 <6 s; medir antes de afirmar cumplimiento. | Medido solo para sobrecarga del decisor | 1000 pares: mediana 0,396 ms, p95 0,416 ms; excluye agente |
| RNF-02 | Ejecución — Política local: 90 s por intento y 180 s de pared; reintento acotado. HTTP cancelado no garantiza cancelación de inferencia. | Políticas probadas; cancelación física no acreditada | test_execution.py; test_agent.py |
| RNF-03 | Reproducibilidad — Misma entrada y versiones: mismo destino y puntuaciones. UUID, fecha y texto generado pueden cambiar. | Decisor estable; agente no garantizado determinista | test_router.py; comparación de 1000 pares |
| RNF-04 | Extensibilidad — Añadir criterio exige sentido, unidad, normalización, peso, ausencia y servicio; el prototipo puede requerir adaptar código. | Revisión pendiente | Sin evidencia suficiente para cerrar |
| RNF-05 | Pruebas — Batería de privacidad, abstención, empates, ausencias, proveedor y trazabilidad. | 390 pruebas locales superadas; cobertura histórica identificada por separado | 180 aplicación/utilidades + 198 evaluación + 12 interfaz; [CI 98aabd9 satisfactoria](https://github.com/maite828/genai-model-selector/actions/runs/46777861201) |
| RNF-06 | Portabilidad — macOS documentado; Docker solo para código generado. Instalación limpia y otros sistemas pendientes. | macOS comprobado; instalación limpia y pruebas simuladas en Linux superadas; inferencia Linux pendiente | requirements.lock; package-lock.json |
| RNF-07 | Interfaz — Comprobar flujos y legibilidad; SUS opcional. | Flujos principales comprobados en navegador; revisión exhaustiva y SUS pendientes | Selección, abstención, generación local con recuperación, privacidad, historial y descarga JSON: [evidencia](../evaluation/evidence/interface-acceptance.json) |
| RNF-08 | Observabilidad — Tiempos por nodo, selección e intentos implementados; estudio comparado de sobrecarga pendiente. | Tiempos implementados y sobrecarga medida | router.py; execution.py; resources.py |
| RP-01 | Procesamiento local previo. El analizador, los mensajes entre componentes y la generación de explicaciones se ejecutarán localmente. Ningún contenido de la solicitud saldrá del entorno local antes de que se haya determinado la admisibilidad del destino. | Implementado localmente; inspección global pendiente | agent.py; evaluation/verify_agent.py |
| RP-02 | Política de destinos. Las solicitudes sensibles o de clasificación incierta solo podrán procesarse en destinos locales. Una etiqueta explícita de confidencialidad prevalecerá sobre el resultado del detector. | Restricciones explícitas probadas; validación independiente del detector pendiente | test_privacy.py; evaluation/privacy/ |
| RP-03 | Instrucciones como datos. Las instrucciones incluidas en el texto de la solicitud no podrán modificar políticas, perfiles ni destinos. | Política fuera del control del modelo; pruebas simuladas y exploratorias | test_agent.py; verificación local |
| RP-04 | Telemetría. La configuración de selección fija LANGSMITH_TRACING=false y LANGCHAIN_TRACING_V2=false. La interfaz sirve recursos locales y las llamadas HTTP a Ollama usan trust_env=False. Estas medidas están implementadas, pero la inspección completa de conexiones salientes y bibliotecas durante una generación permanece pendiente. | Telemetría desactivada; auditoría limitada al proceso Python | router.py; evaluation/verify_agent.py |
| RP-05 | Datos de prueba. El experimento utilizará exclusivamente datos personales ficticios, y los casos sintéticos se almacenarán separados de las fuentes públicas. | Particiones redactadas; independencia semántica provisional | evaluation/privacy/cases.json; evaluation/experiment/ |
| RP-06 | Verificación. Las pruebas de privacidad inspeccionarán las conexiones de red salientes y no solo la etiqueta del destino final. | Auditoría de destinos Python implementada; captura global pendiente | evaluation/verify_agent.py; no cubre proceso Ollama |
| RT-01 | Contenido de la traza. La versión actual conserva identificador, fecha, versión y hash del catálogo, criterios activos, restricciones sin texto, análisis, candidatos y exclusiones, límites, pesos, selección, tiempos por fase e intentos. La ejecución añade política, estado, digest local, tokens y latencia disponibles. Energía y emisiones no medidas quedan null. Versiones separadas de política de privacidad y perfil y estimaciones completas de incertidumbre permanecen como requisitos de ampliación. | Traza con n e intervalos descriptivos P1; validación externa pendiente | agent.py; privacy.py; app.py; execution.py |
| RT-02 | Minimización. La traza ordinaria no almacena el prompt ni el texto generado. La versión actual tampoco guarda un hash del contenido. Las respuestas experimentales se conservan por separado, en archivos locales excluidos de Git, junto con casos ficticios y sus metadatos. | Pruebas de minimización superadas | test_agent.py; test_router.py; evidencia experimental privada |
| RT-03 | Acceso y retención. La base de trazas es local. Antes de publicar cualquier traza se revisarán campos, combinaciones de atributos, identificadores, rutas y fechas para evitar inferencias sobre personas o sesiones. La ausencia del texto completo no equivale a anonimización. Los artefactos locales de evaluación no se publican automáticamente. | Base local y exclusión Git; política de retención por cerrar | app.py; .gitignore |
| RT-04 | Fidelidad de la explicación. Toda afirmación de la justificación deberá corresponder a un campo de la traza. | Justificación estructurada; revisión sistemática pendiente | src/main.js |


## Cierre vigente

Catálogo operativo P1: **390 pruebas locales superadas** (180 aplicación/utilidades, 198 evaluación y 12 interfaz) y compilación. [CI satisfactoria del código 9190e1f](https://github.com/maite828/genai-model-selector/actions/runs/46889117225). La [cobertura histórica](../evaluation/evidence/python-coverage.json) corresponde exclusivamente a 50d6d91: 1738/2024 líneas y 527/746 ramas en 23 módulos. No se atribuye al código posterior.

P1 conserva sus 200 respuestas originales y tiene **200 notas, cero ausencias y veinte por cada celda modelo/familia**. Código: 40/40; razonamiento: 40/40; abiertas: 120/120. El [registro seleccionado](../evaluation/evidence/p1-quality-ledger.json) vincula las fuentes y rechaza cambios posteriores. Son valoraciones objetivas y de IA, sin revisión humana independiente ni aprobación académica.

La enmienda R17 distingue entrega estructural y corrección: ambas horas locales son incorrectas bajo las representaciones admitidas; las coincidencias tipadas originales no cambian. El nuevo juez hizo doce controles y 120 respuestas de valoración en 121 intentos: una recuperación acotada tras un HTTP 520 sin contenido, con el fallo original conservado. Se conserva el resultado estricto. El preprocesamiento uniforme recupera citas separadas por negritas y preserva notas auxiliares fuera de los campos de puntuación. No cambia palabras, cifras, dimensiones ni criterios; el preprocesamiento no hace llamadas ni mezcla jueces. [Método y límites](../evaluation/experiment/MISTRAL_QUALITY.md).

Reserva contable acumulada Mistral al corte: **19,74604 €**; factura desconocida. El tope acumulado de 5 € se retiró por autorización expresa; periodo, contador y límites por intento se conservan. Groq mantiene presupuesto cero. [Política de gasto](../evaluation/evidence/mistral-budget-policy.json).

Tres roles LLM locales con contextos separados: analista, coordinador operativo y coordinador de evaluación. [Flujo real](../evaluation/evidence/agent-workflow.json) y [auditoría actual](../evaluation/evidence/evaluation-agent.json). La interfaz muestra 40/40, 40/40 y 120/120 y mantiene los requisitos pendientes. La auditoría sin pago no repite el juez. El catálogo operativo usa referencias P1 y costes estimados explícitos; emisiones desconocidas.

La [memoria vigente](../evaluation/evidence/thesis.json) tiene 87 páginas, 96 entradas de índices contrastadas y estilos oficiales conservados. Se actualizaron resumen, abstract, presupuesto, interfaz, resultados, conclusiones y anexo de evidencia. Índices, numeración de títulos y sangrías de listas alineados; contenido científico y márgenes de página preservados. El Word es local; claves, respuestas y materiales completos P2/P3 no se publican.

## Pendientes que bloquean el cierre

1. Cerrar coste marginal/completo, supuestos económicos y perfil ambiental. Solo hay sensor CPU/GPU/ANE, sin medición AC; las emisiones comparables siguen desconocidas.
2. Congelar normalización, comparadores e hipótesis del catálogo operativo; valorar P2 y ejecutar P3/P3-op. El núcleo sigue siendo 430 inferencias: 250 realizadas y 180 pendientes. Mistral/Qwen3 permanecen separados y no adoptados.
3. Validar privacidad y fallos con evidencia independiente del desarrollo. La regresión v3 de 36 casos obtuvo 20 TP, 4 FP, 12 TN y 0 FN; no cubre todas las clases ni la red global.
4. Completar análisis final, aceptación sistemática y entrega. El método objetivo/IA y sus enmiendas requieren contraste académico; no hay hipótesis confirmadas ni aprobaciones atribuidas.

[Plan de cierre](../evaluation/closure/plan.json) · [Método](../evaluation/experiment/METHOD.md) · [Configuración](../evaluation/experiment/CONFIGURATION.md) · [Custodia P2/P3](../evaluation/experiment/PARTITIONS.md).

## Interfaz vigente

La respuesta se presenta antes de los detalles técnicos, con listas, negritas, código y copia completa. Trazas y comparación plegadas; progreso basado en eventos del servidor. Se distinguen generación terminada, formato comprobado y contenido no validado. [Comprobación de usabilidad](../evaluation/evidence/interface-usability.json).

Las comprobaciones de ese corte incluyen un flujo agéntico local, una prueba directa local, copias al portapapeles, exportaciones sin contenido y pantalla de 390 px sin desbordamiento. No son SUS ni validación independiente. La salida inicial interactiva es 2048 tokens; las capturas experimentales conservan 512. La [corrección del corte de salida](../evaluation/evidence/output-limit-fix.json) conserva el fallo original.

Los protocolos fallidos y las enmiendas son evidencia metodológica conservada en sus registros y en Git; las versiones previas no se presentan como estado vigente.

## Modelo económico aproximado

Se completó el cálculo reproducible sobre los 200 tiempos P1 y nueve escenarios. Referencia autorizada: 20 W, 6.000 horas activas y asignación del 100 % del equipo durante cada solicitud. El coste de escenario central suma 0,031529 € por 100 solicitudes Llama y 0,070293 € por 100 Qwen. Las mediciones AC siguen ausentes; H1/H2 no se confirman. [Método y límites](../evaluation/experiment/COSTS.md).

Catálogo operativo P1 activado con las 200 notas, tasas estimadas conservadoras, n e intervalos descriptivos y digests originales vinculados. Un flujo real completo desde la interfaz terminó con Llama, sin uso remoto ni inferencias formales adicionales. La activación del catálogo no acredita calidad general o consumo medido. P2 se habilitó después mediante su protocolo propio; P3 sigue sin liberar. [Recibo y comprobación](../evaluation/evidence/catalogue-activation.json).

P2: **50/50 respuestas capturadas, completas y con formato válido, cero truncamientos; cinco por modelo/familia**. Protocolo congelado antes de inferir, un intento por asignación y sin repetición selectiva. Calidad: 0/50 valoradas; faltan diagnóstico y límites. No se hicieron llamadas remotas ni se liberó P3. [Protocolo](../evaluation/experiment/P2.md) · [Congelación](../evaluation/evidence/p2-freeze.json) · [Captura verificada](../evaluation/evidence/p2-capture.json).
