# Compromisos de la memoria y cierre al 7 de diciembre de 2026

Fuente vigente: TFM actualizado, SHA-256 `088dbb45662198d8c1cbecbedcedb5f2d8d3f36d7b2e5e4a009353c31984caec`. La matriz resume compromisos y estados; los protocolos y el historial de Git conservan la procedencia.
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
| RF-05 | Cargar calidad empírica por modelo y familia, con tamaño y evidencia. — Núcleo pendiente — OE2 | Carga implementada; calidad empírica sin consolidar | catalogue.py; P1 con 100 enunciados; 200 resultados P1; código 40/40, razonamiento 38/40 y abiertas 103/120; consolidación pendiente |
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

Corte de código `50d6d91`: **315 pruebas** (162 aplicación/utilidades y 153 evaluación), interfaz compilada y [CI satisfactoria](https://github.com/maite828/genai-model-selector/actions/runs/46557223368). [Cobertura](../evaluation/evidence/python-coverage.json): 1738/2024 líneas (85,87 %) y 527/746 ramas (70,64 %) en 23 módulos; excluye navegador, herramientas experimentales e inferencia real.

P1 conserva sus 200 respuestas locales originales. El [registro vigente](../evaluation/evidence/p1-quality-ledger.json) contabiliza las 200: **181 notas y 19 ausencias**. Código tiene 40/40 valoraciones; razonamiento, 38/40 (dos casos R17 ambiguos); abiertas, 103/120 (16 ausencias por lotes truncados y una cita no verificable). Se declaran procedimientos distintos por familia, exposición previa y cero revisiones humanas o validaciones independientes. No se combinan pasadas históricas, no se imputan ceros y no se activa el catálogo empírico con celdas incompletas.

El [protocolo del juez](../evaluation/experiment/MISTRAL_QUALITY.md) conserva los controles fallidos y explica la enmienda objetiva de formato. Se completaron sesenta llamadas P1, sin repetición selectiva. Reserva Mistral acumulada al cierre de esa pasada: **4,894032 €**, con límite histórico de 5 €. Desde el 01/12/2026 se ha retirado el tope acumulado por autorización expresa; [contador y política](../evaluation/evidence/mistral-budget-policy.json) conservados, factura desconocida. Groq mantiene presupuesto 0 €. La inspección de código incluye un [sondeo post hoc aislado](../evaluation/evidence/code-contract-probe.json), separado de los fixtures originales.

Tres roles locales con contextos separados: analista, coordinador operativo y coordinador de evaluación. [Flujo real](../evaluation/evidence/agent-workflow.json) y [evaluación con captura actual](../evaluation/evidence/evaluation-agent.json). La vista muestra los tres recuentos anteriores y exporta metadatos sin respuestas. Ocho controles directos anteriores acreditan integración de seis locales y dos remotos; no calidad general. El modo demostración usa métricas sintéticas explícitas.

La [memoria vigente](../evaluation/evidence/thesis.json) tiene 87 páginas, 96 entradas de índices verificadas y estilos oficiales conservados. El Word es local; no se publica junto con claves, respuestas o materiales completos P2/P3.

## Pendientes que bloquean el cierre

1. Resolver las ausencias de calidad con un procedimiento explícito, sin escoger respuestas favorables, y aceptar sus límites antes de activar métricas.
2. Cerrar coste marginal/completo, supuestos económicos y perfil ambiental. Solo hay sensor CPU/GPU/ANE, sin medición AC; las emisiones comparables siguen desconocidas.
3. Validar privacidad y fallos con evidencia independiente del desarrollo. La regresión v3 de 36 casos obtuvo 20 TP, 4 FP, 12 TN y 0 FN; no cubre todas las clases ni la red global.
4. Congelar catálogo, normalización, comparadores e hipótesis; ejecutar P2/P3 y P3-op. El núcleo sigue siendo 430 inferencias: 200 realizadas y 230 pendientes; las extensiones Mistral/Qwen3 permanecen separadas y no adoptadas.
5. Completar análisis final, aceptación sistemática y memoria de entrega. No hay hipótesis confirmadas ni aprobación académica atribuida.

[Plan de cierre](../evaluation/closure/plan.json) · [Método](../evaluation/experiment/METHOD.md) · [Configuración](../evaluation/experiment/CONFIGURATION.md) · [Custodia P2/P3](../evaluation/experiment/PARTITIONS.md).

Los pilotos anteriores se consultan en sus protocolos, evidencias y el historial de Git; se retiró la narración duplicada del estado activo. No se borran registros necesarios para explicar decisiones y fallos.

## Interfaz vigente

Corte `6bb2c7f`: **335 pruebas superadas** (169 aplicación/utilidades, 154 evaluación y 12 de interfaz), compilación y CI satisfactorias. La respuesta se presenta antes de los detalles técnicos, con listas, negritas, código y copia completa. Trazas y comparación plegadas; el progreso sigue eventos del servidor. Se distinguen generación terminada, formato comprobado y contenido no validado. [Evidencia vigente](../evaluation/evidence/interface-usability.json).

Comprobación real: un flujo agéntico local, una prueba directa local, copias al portapapeles, exportaciones sin contenido y pantalla de 390 px sin desbordamiento de página. Se conservan las pruebas históricas en Git; esto no es una prueba SUS ni validación independiente. El modelo alteró parte del texto de ejemplo: no se acredita cumplimiento semántico integral.

La salida inicial interactiva es 2048 tokens; las capturas experimentales congeladas mantienen 512. La [corrección del corte de salida](../evaluation/evidence/output-limit-fix.json) conserva el fallo original y su repetición controlada.

Mistral sigue sin tope acumulado configurado, con el mismo contador y [política de gasto](../evaluation/evidence/mistral-budget-policy.json). Estas comprobaciones no hacen llamadas de pago. La última reserva acumulada observada continúa en 4,942608 €, con factura desconocida. Groq no cambia. Calidad empírica consolidada, costes, privacidad independiente, P2/P3 y entrega final siguen pendientes según el plan.
