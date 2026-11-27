# Compromisos de la memoria y cierre al 7 de diciembre de 2026

Fuente: TFM actualizado v2, SHA-256 `0ecf46fd8da5aeb1f6ce2a4daa967b0a9d285af5ed5405a41b24d74916109140`.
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
| CA-08 | Flujo con ambos locales y conexión pública remota controlada; bloqueo de destinos no admisibles. — Llamadas locales reales y captura Groq acreditadas; privacidad integral y catálogo operativo empírico pendientes. | Ejecución local y Groq acreditadas; catálogo empírico pendiente | Verificaciones locales; 69/75 respuestas exploratorias previas |
| RF-01 | Recibir solicitud, familia declarada, perfil y confidencialidad. — Núcleo — OE4 | Implementado; revisión de interfaz parcial | router.py; app.py; test_router.py |
| RF-02 | Analizar localmente sensibilidad por reglas y estimar longitud; conservar tarea declarada. — Núcleo — OE3, OE4 | Implementado; detector imperfecto | privacy.py; test_privacy.py; evaluación inicial: 3 FN/20 sensibles |
| RF-03 | Clasificación avanzada y reclasificación con incertidumbre. — Ampliación — OE3 | Agente local implementado; validación independiente pendiente | agent.py; test_agent.py; evaluation/verify_agent.py |
| RF-04 | Consultar catálogo versionado y declarar origen sintético o empírico. — Núcleo — OE2, OE4 | Implementado | catalogue.py; test_catalogue.py |
| RF-05 | Cargar calidad empírica por modelo y familia, con tamaño y evidencia. — Núcleo pendiente — OE2 | Carga implementada; calidad empírica sin consolidar | catalogue.py; P1 parcial, 0 fichas humanas validadas |
| RF-06 | Distinguir coste marginal y completo con supuestos documentados. — Núcleo pendiente — OE2 | Contabilidad integrada en ejecución; supuestos privados de tarifa y compra registrados; energía AC y amortización pendientes | resources.py; costing.py; test_resources.py; test_costing.py |
| RF-07 | Excluir destinos prohibidos antes de ordenar; registrar motivos. — Núcleo — OE3 | Política probada; detector y red integral pendientes | privacy.py; router.py; test_external.py |
| RF-08 | Registrar energía/emisiones o no estimable; no imputar cero. — Núcleo pendiente — OE2 | Sensor SoC operativo contrastado; cobertura aceptada en ambos bloques; energía AC y emisiones pendientes | energy.py; evaluation/evidence/energy-sustained.json; AC y emisiones desconocidas como null |
| RF-09 | Aplicar restricciones, WSM y desempate estable. — Núcleo — OE4, OE7 | Implementado y probado | router.py; test_router.py |
| RF-10 | Ejecutar destino local y registrar estado; validar vacíos, truncación y formato. — Núcleo implementado; recuperación programada — OE4 | Implementado; ejecución real local acreditada | execution.py; test_execution.py; verificación local |
| RF-11 | Abstenerse con conjunto vacío sin relajar restricciones. — Núcleo — OE4 | Implementado y probado | test_router.py; test_agent.py |
| RF-12 | Mostrar justificación basada en campos de la traza. — Núcleo — OE3 | Implementado; auditoría sistemática pendiente | src/main.js; traza estructurada |
| RF-13 | Guardar decisión y métricas sin prompt ni respuesta. — Núcleo — OE3, OE4 | Implementado y probado | app.py; test_router.py; test_agent.py |
| RF-14 | Comparar WSM, B1 y B2 sobre matriz congelada. — Núcleo pendiente — OE6 | Pendiente de matriz congelada y perfiles válidos | P2/P3 sin abrir |
| RF-15 | Ofrecer interfaz de solicitud, selección, ejecución y consulta. — Núcleo — OE8 | Implementado; comprobación parcial de interfaz | index.html; src/main.js |
| RF-16 | Medir la sobrecarga del grafo frente a las mismas funciones directas. — Núcleo pendiente — OE6 | Medido en catálogo de demostración | evaluation/benchmark_overhead.py; 1000 pares, igualdad comprobada |
| RF-17 | AHP/TOPSIS y autonomía avanzada; adaptador externo disponible con evaluación pendiente. — Ampliación — OE7 | Adaptador externo implementado; AHP/TOPSIS y evaluación pendientes | external.py; test_external.py; test_groq.py |
| RNF-01 | Rendimiento — Objetivo: mediana de sobrecarga <3 s y p95 <6 s; medir antes de afirmar cumplimiento. | Medido solo para sobrecarga del decisor | 1000 pares: mediana 0,396 ms, p95 0,416 ms; excluye agente |
| RNF-02 | Ejecución — Política local: 90 s por intento y 180 s de pared; reintento acotado. HTTP cancelado no garantiza cancelación de inferencia. | Políticas probadas; cancelación física no acreditada | test_execution.py; test_agent.py |
| RNF-03 | Reproducibilidad — Misma entrada y versiones: mismo destino y puntuaciones. UUID, fecha y texto generado pueden cambiar. | Decisor estable; agente no garantizado determinista | test_router.py; comparación de 1000 pares |
| RNF-04 | Extensibilidad — Añadir criterio exige sentido, unidad, normalización, peso, ausencia y servicio; el prototipo puede requerir adaptar código. | Revisión pendiente | Sin evidencia suficiente para cerrar |
| RNF-05 | Pruebas — Batería obligatoria de privacidad, abstención, empates, ausencias, proveedor y trazabilidad; cobertura y CI se informarán cuando se midan. | 106 pruebas automáticas superadas; CI Linux superada; cobertura pendiente | 77 núcleo + 20 calibración + 9 piloto; Actions 46070839859 |
| RNF-06 | Portabilidad — macOS documentado; Docker solo para código generado. Instalación limpia y otros sistemas pendientes. | macOS comprobado; instalación limpia y pruebas simuladas en Linux superadas; inferencia Linux pendiente | requirements.lock; package-lock.json |
| RNF-07 | Interfaz — Comprobar flujos y legibilidad; SUS opcional. | Revisión parcial; SUS opcional pendiente | Interfaz de aclaración comprobada |
| RNF-08 | Observabilidad — Tiempos por nodo, selección e intentos implementados; estudio comparado de sobrecarga pendiente. | Tiempos implementados y sobrecarga medida | router.py; execution.py; resources.py |
| RP-01 | Procesamiento local previo. El analizador, los mensajes entre componentes y la generación de explicaciones se ejecutarán localmente. Ningún contenido de la solicitud saldrá del entorno local antes de que se haya determinado la admisibilidad del destino. | Implementado localmente; inspección global pendiente | agent.py; evaluation/verify_agent.py |
| RP-02 | Política de destinos. Las solicitudes sensibles o de clasificación incierta solo podrán procesarse en destinos locales. Una etiqueta explícita de confidencialidad prevalecerá sobre el resultado del detector. | Restricciones explícitas probadas; FN del detector pendientes | test_privacy.py; evaluation/privacy/ |
| RP-03 | Instrucciones como datos. Las instrucciones incluidas en el texto de la solicitud no podrán modificar políticas, perfiles ni destinos. | Política fuera del control del modelo; pruebas simuladas y exploratorias | test_agent.py; verificación local |
| RP-04 | Telemetría. La configuración de selección fija LANGSMITH_TRACING=false y LANGCHAIN_TRACING_V2=false. La interfaz sirve recursos locales y las llamadas HTTP a Ollama usan trust_env=False. Estas medidas están implementadas, pero la inspección completa de conexiones salientes y bibliotecas durante una generación permanece pendiente. | Telemetría desactivada; auditoría limitada al proceso Python | router.py; evaluation/verify_agent.py |
| RP-05 | Datos de prueba. El experimento utilizará exclusivamente datos personales ficticios, y los casos sintéticos se almacenarán separados de las fuentes públicas. | Casos ficticios etiquetados; particiones finales pendientes | evaluation/privacy/cases.json; evaluation/calibration/ |
| RP-06 | Verificación. Las pruebas de privacidad inspeccionarán las conexiones de red salientes y no solo la etiqueta del destino final. | Auditoría de destinos Python implementada; captura global pendiente | evaluation/verify_agent.py; no cubre proceso Ollama |
| RT-01 | Contenido de la traza. La versión actual conserva identificador, fecha, versión y hash del catálogo, criterios activos, restricciones sin texto, análisis, candidatos y exclusiones, límites, pesos, selección, tiempos por fase e intentos. La ejecución añade política, estado, digest local, tokens y latencia disponibles. Energía y emisiones no medidas quedan null. Versiones separadas de política de privacidad y perfil y estimaciones completas de incertidumbre permanecen como requisitos de ampliación. | Traza ampliada; incertidumbre cuantitativa pendiente | agent.py; privacy.py; app.py; execution.py |
| RT-02 | Minimización. La traza ordinaria no almacena el prompt ni el texto generado. La versión actual tampoco guarda un hash del contenido. Las respuestas experimentales se conservan por separado, en archivos locales excluidos de Git, junto con casos ficticios y sus metadatos. | Pruebas de minimización superadas | test_agent.py; test_router.py; evidencia experimental privada |
| RT-03 | Acceso y retención. La base de trazas es local. Antes de publicar cualquier traza se revisarán campos, combinaciones de atributos, identificadores, rutas y fechas para evitar inferencias sobre personas o sesiones. La ausencia del texto completo no equivale a anonimización. Los artefactos locales de evaluación no se publican automáticamente. | Base local y exclusión Git; política de retención por cerrar | app.py; .gitignore |
| RT-04 | Fidelidad de la explicación. Toda afirmación de la justificación deberá corresponder a un campo de la traza. | Justificación estructurada; revisión sistemática pendiente | src/main.js |

## Calendario de trabajo propuesto

| Fechas | Resultado verificable | Dependencia |
| --- | --- | --- |
| 27–28/11 | Integración del agente, trazas, privacidad y medición de sobrecarga; conservar también fallos | Incremento en curso |
| 28–30/11 | Ampliar P1 a 100 solicitudes, capturar y valorar; acordar supuestos económicos y sensor energético | Disponibilidad del equipo y revisión real de Maite y Arturo |
| 01–02/12 | Consolidar calidad por modelo/familia, congelar hipótesis y comparadores; diagnóstico P2 | P1 suficiente y revisión humana registrada |
| 03–04/12 | Congelar configuración y ejecutar P3/P3-op una sola vez; conservar fallos y abstenciones | Protocolo fijado antes de abrir P3 |
| 05–06/12 | Analizar resultados; actualizar tablas, capturas, diagramas y memoria; revisar referencias | Evidencia experimental completa |
| 07/12 | Revisión de entrega y trazabilidad entre documento, código y resultados | Visto bueno de autores; pendientes visibles |

Este calendario no convierte datos pendientes en resultados. Si una dependencia no se cumple, se registra el incumplimiento y se comunica; el alcance no se reduce automáticamente. AHP/TOPSIS y SUS siguen identificados como ampliaciones en la memoria.

El presupuesto remoto continúa en 0 EUR y las cuotas de Groq no se han ampliado. No se han abierto P2/P3. Las propuestas de evaluación hechas por IA no equivalen a validaciones de Maite ni de Arturo.

CI del código `848a19a` superada en [GitHub Actions](https://github.com/maite828/genai-model-selector/actions/runs/46070839859): instalación limpia, compilación y 106 pruebas. No incluye inferencia real en Linux ni medición de cobertura.

Incremento de contabilidad: 83 pruebas del núcleo superadas. La traza local incorpora coste eléctrico y amortización separados; los valores no calculables permanecen null. La captura de potencia requiere autenticación de administrador en Terminal. No hay medición energética real ni supuestos de vida útil adoptados.

Sensor: seis muestras reales de powermetrics leídas y contrastadas en macOS. Potencia estimada de CPU/GPU/ANE, sin carga controlada ni precisión calibrada. Lector y controlador de prueba local preparados; la captura con ambos modelos aún no se ha ejecutado. El acceso automático a Terminal fue bloqueado por la herramienta, por lo que el controlador requiere arranque interactivo del usuario. No se calcula coste eléctrico a partir de esta sonda parcial.

Primera captura controlada completada: 120 muestras y seis generaciones terminadas. Reanálisis v2 conserva el fallo inicial por redondeo. Las ventanas breves impiden comparación energética (Llama sin cobertura interior y Qwen parcial); electricidad del ordenador completo y ranking energético siguen pendientes. La coincidencia literal 0/3 y 3/3 se conserva como comprobación de desarrollo, sin puntuación global.

Ensayo ampliado preparado: tarea larga comprobada localmente (16,35 s Llama; 32,07 s Qwen), control de duración y criterios de cobertura definidos antes de la siguiente captura. Sensor de 240 muestras; validación del diseño con transportes simulados. Aún sin captura ampliada ni ranking energético.

Corte energético del 28/11/2026: captura sostenida de 240 muestras, cuatro generaciones completadas y cobertura temporal del 86,82 % y 96,08 %. Reanálisis idéntico y hashes de código contrastados. Se cierra la comprobación operativa de lectura, sincronización conservadora y aceptación de cobertura. Precisión física del sensor, consumo AC, coste real, amortización y comparación experimental siguen pendientes. No se necesita repetir este ensayo de factibilidad ni incorporar estos valores al catálogo.

Memoria actualizada el 28/11: versión v3 conservando estilos, secciones, numeración, cabeceras y pies UNIR; 84 páginas y 96 entradas de índice verificadas. Código de corte 919eda7; auditoría de calidad sin inferencias nuevas, fichas humanas sin notas. El archivo Word se entrega localmente; en Git solo se publica su hash y ficha de verificación en evaluation/evidence/thesis-v3.json. P1 completo y revisión humana siguen pendientes.
