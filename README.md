# GenAI Model Selector

Sistema agéntico para la selección de modelos de inteligencia artificial generativa bajo restricciones de coste, privacidad y sostenibilidad.

Prototipo desarrollado como Trabajo Fin de Máster (Máster Universitario en Inteligencia Artificial, UNIR) por **Luz Maite Echeverry Molina** y **Arturo Henry Torres Zenteno**. La versión descrita en la memoria corresponde al commit `f221b28`.

---

## Qué hace

Para cada solicitud de texto o código, el sistema decide qué modelo debe responderla:

1. **Filtra** los modelos que no cumplen las restricciones: privacidad, presupuesto, calidad mínima y disponibilidad de métricas.
2. **Ordena** los modelos admisibles mediante una suma ponderada (WSM) de calidad, coste y, cuando hay datos, emisiones.
3. **Ejecuta** la solicitud en el modelo elegido, con límites de tiempo y de reintentos, o **se abstiene** si ningún modelo es admisible.
4. **Registra** una traza de la decisión (candidatos, exclusiones, pesos, selección e intentos) sin guardar el texto de la solicitud ni de la respuesta.

Las decisiones son deterministas: con la misma entrada y el mismo catálogo, se elige siempre el mismo destino con la misma puntuación.

## Componentes principales

| Capa | Componentes | Función |
| --- | --- | --- |
| Agentes (Qwen2.5 local) | `agent.py`, `agent_workflow_runtime.py`, `evaluation_agent.py` | Analista, coordinador operativo y coordinador de evaluación, cada uno con su propio contexto y un conjunto cerrado de herramientas. |
| Privacidad y selección | `runtime_privacy.py`, `privacy.py`, `router.py` | Guarda de privacidad, restricciones y grafo de selección (LangGraph): análisis → evaluación → decisión. |
| Ejecución | `execution.py`, `direct.py`, `external.py`, `verification.py` | Ejecución local (Ollama) y remota (Groq, Mistral), con control de cuota y gasto, y validación de formato. |
| Catálogo y recursos | `catalogue.py`, `resources.py`, `costing.py`, `energy.py` | Catálogo con procedencia de los datos, estimación de coste y lectura de energía. |
| API e interfaz | `app.py`, `src/`, `index.html` | API FastAPI e interfaz web local. |

Los agentes no pueden modificar la privacidad, el presupuesto, los pesos ni el destino elegido por WSM: solo proponen análisis o piden aclaraciones.

## Requisitos

- Git, Python 3.14 y Node.js 22 con npm. El entorno verificado usa Python 3.14.5.
- [Ollama](https://ollama.com) en ejecución, con los modelos `llama3.2:latest` y `qwen2.5:latest` ya descargados (la instalación no los descarga).
- Opcional: claves de API de Groq o Mistral para los destinos remotos. No se incluyen en el repositorio. Groq se usa con su plan gratuito (presupuesto de 0 €) y Mistral, con un contador de gasto persistente; el gasto total del proyecto en Mistral se mantiene dentro del presupuesto de 10 € ([detalle](docs/MISTRAL.md)).

La inferencia se ha verificado en macOS (Apple M4). La instalación y las pruebas se verifican también en Ubuntu 24.04 mediante integración continua.

## Instalación y ejecución

```sh
git clone https://github.com/maite828/genai-model-selector.git
cd genai-model-selector
python3 -m venv .venv
.venv/bin/pip install -r requirements.lock
npm ci
npm run build
.venv/bin/python run_local.py
```

A continuación, abrir <http://127.0.0.1:8765>.

`run_local.py` arranca la aplicación con el catálogo operativo obtenido en la caracterización P1. Para explorar solo la selección y la interfaz, sin generar respuestas, puede arrancarse directamente con Uvicorn; en ese caso se usa el catálogo de demostración, salvo que se indique otro con `TFM_CATALOG_PATH`:

```sh
.venv/bin/uvicorn app:app --host 127.0.0.1 --port 8765
```

La aplicación solo escucha en la interfaz local (*loopback*) y exige un token de sesión para las operaciones de escritura.

## Uso de la interfaz

| Pestaña | Uso |
| --- | --- |
| **Resolver** | Introducir la solicitud, la privacidad y los límites de coste y de salida. «Generar respuesta» usa el flujo con agentes; «Comparar sin generar» muestra qué modelo se elegiría sin ejecutarlo. |
| **Probar modelo** | Ejecutar directamente un modelo concreto, local o remoto. Para los remotos hay que marcar los datos como públicos y autorizar el envío; las reglas de privacidad se siguen aplicando. |
| **Modelos** | Consultar el catálogo y los destinos configurados. |
| **Historial** | Ver las últimas decisiones (solo metadatos) y borrarlas. |
| **Evaluación** | Consultar los resultados de las fases experimentales y del corpus complementario, sin ejecutar modelos. |
| **Guía de uso** | Ayuda de cada pestaña, glosario y explicación de abstenciones y fallos. |

La respuesta indica por separado si la generación terminó, si el formato es válido y que el contenido no está validado. La nota de calidad Q_IA se muestra entre 0 y 1 y no es una probabilidad de acierto.

## Pruebas

```sh
.venv/bin/python -m unittest -q
.venv/bin/python -m unittest discover -s evaluation/experiment -q
.venv/bin/python -m unittest discover -s evaluation/privacy -q
node --test tests/*.test.js
npm run build
```

En `f221b28` se superan 468 pruebas: 198 de la aplicación y utilidades, 242 de las herramientas de evaluación, 8 de privacidad y 20 de la interfaz, además de la compilación. Las pruebas no ejecutan inferencias reales. La cobertura del código Python es de 2.006 de 2.362 líneas (84,93 %) y de 605 de 882 ramas (68,59 %) en 26 módulos ([detalle](evaluation/evidence/python-coverage-runtime.json)).

Para medir de nuevo la cobertura, instalar `requirements.qa.txt` y ejecutar:

```sh
python evaluation/measure_coverage.py --output data/qa/nueva-medicion
```

## Evaluación experimental

La evaluación se organiza en fases con protocolos fijados antes de cada captura. Los métodos se describen en [METHOD.md](evaluation/experiment/METHOD.md) y la configuración de los modelos en [CONFIGURATION.md](evaluation/experiment/CONFIGURATION.md).

| Fase | Contenido | Resultado | Evidencia |
| --- | --- | --- | --- |
| **P1** | Caracterización: 100 solicitudes de cinco familias de tareas en Llama 3.2 y Qwen2.5. | 200 respuestas con nota; base del catálogo operativo. | [p1-quality-ledger.json](evaluation/evidence/p1-quality-ledger.json) |
| **P2** | Ajuste de límites con un protocolo propio. | 49 notas de 50 respuestas; razonamiento y redacción excluidas de la prueba final. | [p2-quality.json](evaluation/evidence/p2-quality.json) |
| **P3** | Prueba final: WSM frente a B1 (mejor modelo admisible por familia) y B2 (candidato más barato). | 147 notas de 150 respuestas. WSM y B1 coinciden en las 75 decisiones; no hay ahorro frente a B1. | [p3-comparison.json](evaluation/evidence/p3-comparison.json) |
| **P3-op** | Ejecución operativa de las decisiones de P3. | 30 registros: 12 abstenciones y 18 ejecuciones locales completas. | [p3-op.json](evaluation/evidence/p3-op.json) |

La calidad (Q_IA) combina comprobaciones objetivas (pruebas de código, comparación con referencias) y una rúbrica aplicada por Mistral Large 4 en las tareas abiertas ([protocolo](evaluation/experiment/MISTRAL_QUALITY.md)). El coste local se estima con un modelo de electricidad y amortización del equipo (20 W y 6.000 horas de vida útil, con nueve escenarios de sensibilidad) ([COSTS.md](evaluation/experiment/COSTS.md)). El análisis económico y energético de esta entrega se cierra con estas estimaciones: no incluye una medición del consumo en el enchufe ni emisiones comparables, por lo que la hipótesis de emisiones (H2) no es evaluable ([alcance](evaluation/evidence/energy-estimation-scope.json)).

Análisis complementarios:

- **Sensibilidad a los pesos** ([posthoc-weights.json](evaluation/evidence/posthoc-weights.json)): once pesos de calidad sobre las 75 decisiones de P3; el modelo elegido solo cambia entre los pesos 0,4 y 0,5.
- **Ampliaciones de razonamiento** con [Mistral](evaluation/experiment/MISTRAL.md) y [Qwen3](evaluation/experiment/QWEN3.md), analizadas aparte del núcleo porque su configuración es distinta.
- **Corpus público complementario** ([ARTURO_CORPUS.md](evaluation/complementary/ARTURO_CORPUS.md)): 315 preguntas de Global-MMLU, MGSM y MBPP, separadas del núcleo.

## Privacidad y datos

- **Guarda de privacidad (v4).** Se aplica en las API de selección, ejecución directa y coordinación. Si detecta datos protegidos en una solicitud marcada como pública, la reclasifica como sensible, y las solicitudes sensibles solo pueden ir a destinos locales ([RUNTIME.md](evaluation/privacy/RUNTIME.md)).
- **Resultados del detector.** En 32 casos de evaluación: 16 verdaderos positivos, 0 falsos negativos, 2 falsos positivos y 14 verdaderos negativos ([privacy-runtime.json](evaluation/evidence/privacy-runtime.json)). En las 120 preguntas del corpus complementario: 60 VP, 0 FN, 4 FP y 56 VN.
- **Revisión humana de las etiquetas.** Una persona que declara no haber participado en el desarrollo revisó una a una las etiquetas de los 32 casos de evaluación, sin dejar ninguno sin decidir, y coincidió con todas. Los resultados del detector se mantienen: sensibilidad de 16/16 y precisión de 16/18 ([resultado](evaluation/evidence/privacy-human-review.json), [reconciliación](evaluation/evidence/privacy-human-review-audit.json), [procedimiento](evaluation/privacy/INDEPENDENT_REVIEW.md)). Las condiciones de independencia son autodeclaradas; la evaluación con un conjunto de casos nuevo y la medida del acuerdo entre dos revisores quedan pendientes.
- **Tráfico de red.** Una captura de paquetes en un entorno aislado confirmó que los 1.049 paquetes atribuidos usaban solo direcciones locales ([PACKET_TRANSPORT_V2.md](evaluation/privacy/PACKET_TRANSPORT_V2.md)).
- **Telemetría.** El trazado externo de LangSmith/LangChain está desactivado y la interfaz sirve todos sus recursos en local.
- **Datos guardados.** El historial (SQLite) conserva solo metadatos de las decisiones, sin solicitud ni respuesta, hasta que se usa «Borrar historial»; no hay caducidad automática ni borrado seguro del disco. Las claves, los contadores de presupuesto, las respuestas experimentales y los originales de P2 y P3 se guardan fuera del repositorio.

En una copia nueva del repositorio no están los registros privados de las capturas: la pestaña «Evaluación» mostrará el progreso incompleto, pero el catálogo P1 y el selector funcionan con normalidad.

## Limitaciones conocidas

- Queda pendiente evaluar el detector de privacidad con casos nuevos: los casos actuales se prepararon con ayuda de IA y sus etiquetas las revisó una sola persona. Las pruebas de red tampoco cubren el entorno de uso habitual ni toda la máquina.
- El coste y la energía son estimaciones: no hay medición del consumo en el enchufe ni emisiones comparables entre modelos, que quedan como trabajo futuro. El sensor de energía estima CPU, GPU y ANE del equipo, sin atribución exclusiva al modelo.
- La calidad Q_IA no está calibrada frente a evaluadores humanos.
- La interfaz no se ha evaluado con usuarios, y la instalación no se ha verificado en una segunda máquina.
- La caracterización solo es válida para las versiones exactas de los modelos evaluados: otra versión no hereda sus datos y el catálogo la bloquea.

## Estructura del repositorio

| Ubicación | Contenido |
| --- | --- |
| `app.py`, `router.py`, `agent.py` | API, grafo de selección y agente analista. |
| `agent_workflow_runtime.py`, `evaluation_agent.py` | Coordinadores operativo y de evaluación (`agent_workflow.py` conserva la versión usada en el experimento). |
| `direct.py`, `connections.py` | Ejecución directa e inventario de proveedores. |
| `execution.py`, `external.py`, `privacy.py` | Ejecución y controles. |
| `catalogue.py`, `resources.py`, `costing.py`, `energy.py`, `verification.py` | Catálogo, métricas y validación de salidas. |
| `src/`, `index.html` | Interfaz web. |
| `config/` | Catálogos y plantillas de configuración, sin credenciales. |
| `evaluation/experiment/` | Protocolos, materiales y herramientas de evaluación. |
| `evaluation/privacy/`, `evaluation/energy/` | Comprobaciones de privacidad e instrumentación de energía. |
| `evaluation/evidence/` | Registros de evidencia de cada resultado. |
| `test_*.py`, `tests/` | Pruebas de la aplicación y de la interfaz. |

## Documentación

- [Estado y requisitos](docs/STATUS.md)
- [Método de evaluación](evaluation/experiment/METHOD.md)
- [Modelos y parámetros](evaluation/experiment/CONFIGURATION.md)
- [Custodia de las particiones P2 y P3](evaluation/experiment/PARTITIONS.md)
- [Energía y costes](evaluation/energy/README.md)
- [Conexión externa y Groq](docs/EXTERNAL.md)
- [Mistral, *tokens* y presupuesto](docs/MISTRAL.md)
- [Correcciones y diagnósticos conservados](evaluation/experiment/CORRECTIONS.md)
