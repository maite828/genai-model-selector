# GenAI Model Selector

Prototipo del TFM grupal de Luz Maite Echeverry y Arturo Torres: selección de modelos generativos con restricciones de privacidad y criterios de calidad, coste y sostenibilidad.

## Ejecutar

Requisitos: Python 3.11 o posterior y Node.js. El entorno verificado utiliza Python 3.14.5.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.lock
npm ci
npm run build
.venv/bin/python run_local.py
```

Abrir [localhost:8765](http://127.0.0.1:8765). La ejecución local requiere Ollama activo y `llama3.2:latest` y `qwen2.5:latest` ya instalados; no se descargan automáticamente.

Para explorar solo selección e interfaz, sin generar respuestas:

```sh
.venv/bin/uvicorn app:app --host 127.0.0.1 --port 8765
```

## Estado actual

La aplicación incluye interfaz local, selección WSM, restricciones de privacidad, abstención, ejecución Ollama, recuperación acotada e historial de trazas sin prompt ni respuesta. El analizador agéntico opcional utiliza herramientas locales y puede pedir aclaraciones; las restricciones se aplican en código. Hay un adaptador externo genérico y configuración opcional para Groq Free.

**El catálogo predeterminado es de demostración:** sus métricas sintéticas no son resultados empíricos. La evaluación formal del TFM sigue pendiente. El detector de sensibilidad tiene errores conocidos y la inspección completa de comunicaciones todavía no está cerrada.

Se han preparado 100 casos P1, 25 P2 y 75 P3. La [rúbrica vigente v3](evaluation/experiment/RUBRIC.md) corrige la cobertura de JSON; la revisión técnica sustituyó seis casos y registró 194 grupos propuestos, sin validación humana independiente. Los dos generadores locales tienen una configuración técnica identificada por hashes y existen 200 asignaciones P1 preparadas, sin inferencias formales. El capturador P1 ya está implementado y probado con dos controles locales; se adopta evaluación objetiva y asistida por IA en lugar de dos revisiones personales. Faltan captura formal, evaluación de respuestas, catálogo empírico y comparación WSM/B1/B2. La energía disponible es una estimación CPU/GPU/ANE, no consumo total de enchufe. Presupuesto autorizado de API: 0 €.

## Documentación necesaria

- [Estado y requisitos del TFM](docs/STATUS.md).
- [Método de evaluación objetivo e IA](evaluation/experiment/METHOD.md).
- [Material de caracterización P1](evaluation/experiment/README.md).
- [Modelos y parámetros fijados](evaluation/experiment/CONFIGURATION.md).
- [Custodia de P2/P3](evaluation/experiment/PARTITIONS.md).
- [Energía y costes](evaluation/energy/README.md).
- [Conexión externa y Groq](docs/EXTERNAL.md).

## Estructura

| Ubicación | Contenido |
| --- | --- |
| `app.py`, `router.py`, `agent.py` | API, selección y analizador local |
| `execution.py`, `external.py`, `privacy.py` | Ejecución y controles |
| `catalogue.py`, `resources.py`, `costing.py`, `energy.py`, `verification.py` | Catálogo, métricas y validación de salidas |
| `src/`, `index.html` | Interfaz |
| `config/` | Demostración y plantillas sin credenciales |
| `evaluation/experiment/` | Materiales, configuración y herramientas vigentes |
| `evaluation/privacy/`, `evaluation/energy/` | Comprobaciones de privacidad e instrumentación |
| `evaluation/evidence/` | Evidencias mínimas del estado actual |
| `evaluation/closure/plan.json` | Compromisos pendientes de cierre |
| `test_*.py` | Pruebas de la aplicación |

## Captura de P1

```sh
.venv/bin/python evaluation/experiment/capture.py data/experiment/p1_prepared
```

La captura P1 vigente tiene **200 resultados locales**, con estados y límites en [su resumen de evidencia](evaluation/evidence/p1-capture.json). Las pruebas originales de código están ejecutadas (16/20 funciones Llama y 19/20 Qwen superan todos sus fixtures); Q_IA permanece pendiente y el catálogo sigue sintético.

Por defecto solo verifica la preparación, sin red. La generación exige activación explícita y un registro técnico de evidencias del método objetivo/IA. La [guía de configuración](evaluation/experiment/CONFIGURATION.md#capturador-p1-vigente) describe captura, controles y reanudación. Las respuestas quedan en `data/`, fuera de Git; P3 no se ejecuta por esta ruta.

## Comprobar

```sh
.venv/bin/python -m unittest -q
.venv/bin/python -m unittest discover -s evaluation/experiment -q
npm run build
```

Validación vigente: **166 pruebas superadas** (114 de aplicación/utilidades y 52 de materiales/evaluación) e interfaz compilada. Estas pruebas no ejecutan inferencias reales. GitHub Actions repite instalación, compilación y pruebas simuladas. Su resultado corresponde al commit de cada ejecución; no demuestra que el experimento esté terminado.

Los secretos, respuestas, revisiones, bases locales y materiales completos P2/P3 permanecen en `data/`, excluido de Git. Los pilotos e informes anteriores se conservan en el [historial anterior a la limpieza](https://github.com/maite828/genai-model-selector/tree/e78942b704a097539db4e73d86370bcd7367935e).

Las [correcciones y diagnósticos de calidad](evaluation/experiment/CORRECTIONS.md) registran también los ensayos que no superaron sus umbrales. Los seis controles Groq son exploratorios; no habilitan automáticamente una política ni un catálogo empírico.
