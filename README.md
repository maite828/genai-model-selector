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

La aplicación incluye interfaz local, selección WSM, restricciones de privacidad, abstención, ejecución Ollama, recuperación acotada e historial de trazas sin prompt ni respuesta. El analizador agéntico opcional utiliza herramientas locales y puede pedir aclaraciones; las restricciones se aplican en código. Hay un adaptador externo genérico y perfiles opcionales para Groq Free y Mistral de pago con presupuesto acotado.

**El catálogo predeterminado es de demostración:** sus métricas sintéticas no son resultados empíricos. La evaluación formal del TFM sigue pendiente. El detector de sensibilidad tiene errores conocidos y la inspección completa de comunicaciones todavía no está cerrada.

Se han preparado 100 casos P1, 25 P2 y 75 P3. P1 conserva 200 respuestas locales originales. Las cuarenta funciones se probaron y se inspeccionaron con asistencia de IA: seis incumplimientos, una duda y 33 sin incidencia adicional identificada. La primera valoración local de 120 respuestas abiertas produjo 51 notas elegibles. Las revisiones posteriores del evaluador y sus fallos se conservan: el piloto remoto tiene 29 notas en 75 respuestas intentadas; no se mezclan protocolos ni se promueven esas notas al catálogo. El último control perdió su cuerpo por una excepción del lector; se declara sin nota y sin repetición. La consolidación de calidad, costes, perfiles y P2/P3 sigue pendiente. La energía disponible estima CPU/GPU/ANE, no consumo total de enchufe.

Mistral Large 4 está integrado con reasoning_effort=low, salida máxima 4096 y endpoint europeo. Una llamada ficticia pública terminó correctamente: 57 tokens de entrada, 52 de salida, de ellos 43 de razonamiento y 9 visibles derivados. Presupuesto total autorizado: 5 €; reserva del control 0,048576 € y acumulada del proyecto 1,020096 € tras P1, coste facturado desconocido. Groq mantiene su perfil Free y presupuesto 0 €. El catálogo activo sigue siendo de demostración; el control no lo valida. La caracterización posterior se detalla más abajo.

## Documentación necesaria

- [Estado y requisitos del TFM](docs/STATUS.md).
- [Método de evaluación objetivo e IA](evaluation/experiment/METHOD.md).
- [Material de caracterización P1](evaluation/experiment/README.md).
- [Modelos y parámetros fijados](evaluation/experiment/CONFIGURATION.md).
- [Custodia de P2/P3](evaluation/experiment/PARTITIONS.md).
- [Energía y costes](evaluation/energy/README.md).
- [Conexión externa y Groq](docs/EXTERNAL.md).
- [Mistral, tokens y presupuesto](docs/MISTRAL.md).

## Estructura

| Ubicación | Contenido |
| --- | --- |
| `app.py`, `router.py`, `agent.py` | API, selección y analizador local |
| `direct.py`, `connections.py` | Ejecución directa e inventario de proveedores |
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

La captura P1 vigente tiene **200 resultados locales**, con estados y límites en [su resumen de evidencia](evaluation/evidence/p1-capture.json). Las pruebas originales de código están ejecutadas (16/20 funciones Llama y 19/20 Qwen superan todos sus fixtures); la consolidación de Q_IA permanece pendiente y el catálogo sigue siendo de demostración.

Por defecto solo verifica la preparación, sin red. La generación exige activación explícita y un registro técnico de evidencias del método objetivo/IA. La [guía de configuración](evaluation/experiment/CONFIGURATION.md#capturador-p1-vigente) describe captura, controles y reanudación. Las respuestas quedan en `data/`, fuera de Git; P3 no se ejecuta por esta ruta.

## Comprobar

```sh
.venv/bin/python -m unittest -q
.venv/bin/python -m unittest discover -s evaluation/experiment -q
npm run build
```

Validación vigente: **262 pruebas superadas** (138 de aplicación/utilidades y 124 de materiales/evaluación) e interfaz compilada. Estas pruebas no ejecutan inferencias reales. GitHub Actions repite instalación, compilación y pruebas simuladas. Su resultado corresponde al commit de cada ejecución; no demuestra que el experimento esté terminado.

Los secretos, respuestas, revisiones, bases locales y materiales completos P2/P3 permanecen en `data/`, excluido de Git. Los pilotos e informes anteriores se conservan en el [historial anterior a la limpieza](https://github.com/maite828/genai-model-selector/tree/e78942b704a097539db4e73d86370bcd7367935e).

Las [correcciones y diagnósticos de calidad](evaluation/experiment/CORRECTIONS.md) registran también los ensayos que no superaron sus umbrales. Los seis controles Groq son exploratorios; no habilitan automáticamente una política ni un catálogo empírico.

La [valoración de P1](evaluation/experiment/GRADING.md) conserva incertidumbre y fallos del instrumento. Evidencias: [desarrollo de calidad](evaluation/evidence/p1-quality-development.json), [contratos de código](evaluation/evidence/code-contract-audit.json) y [conexión Mistral](evaluation/evidence/mistral-connection.json).

Cobertura Python: 1385/1606 líneas (86,24 %) y 420/574 ramas (73,17 %) en 21 módulos de la raíz. Excluye navegador e inferencia real; mide ejecución de código, no suficiencia de las aserciones. [Evidencia y alcance](evaluation/evidence/python-coverage.json). Para repetir: instalar `requirements.qa.txt` y ejecutar `python evaluation/measure_coverage.py --output data/qa/nueva-medicion`.

La [CI del código verificado 4a1aba2](https://github.com/maite828/genai-model-selector/actions/runs/46538970854) terminó satisfactoriamente. La [memoria actualizada](evaluation/evidence/thesis.json) conserva 86 páginas y 96 entradas de índices contrastadas; el Word permanece como documento local, sin credenciales ni datos completos P2/P3 en el repositorio.

## Caracterización remota vigente

Caracterización Mistral P1 completada: veinte solicitudes públicas originales de razonamiento, veinte respuestas sin truncar y 19/20 coincidencias JSON tipadas. En esas mismas solicitudes locales originales: Llama 1/20 y Qwen 1/20. La única discrepancia Mistral es la representación de una hora, numérica frente a la cadena de referencia; el contrato original era ambiguo. La observación posterior no cambia el 19/20. Salida remota máxima 4096, incluido razonamiento, frente a 512 locales; contraste descriptivo, sin afirmar superioridad a igual cómputo ni calidad general.

El lote informó 2123 tokens de entrada y 8855 de salida, de ellos 8276 de razonamiento y 579 visibles derivados. Reserva tras este lote, incluido el control previo: 1,020096 € de los 5 € autorizados; no es coste facturado ni saldo consultado de la cuenta. [Protocolo y ejecución](evaluation/experiment/MISTRAL.md) · [Evidencia y límites](evaluation/evidence/mistral-reasoning.json). P2/P3 siguen sin ejecutarse y el catálogo no se activa con estas coincidencias.

## Candidato local de razonamiento

Qwen3 8B Q4_K_M registró veinte intentos en los casos P1 originales de razonamiento: 19 completados técnicamente, 0 truncados y 17/20 coincidencias JSON tipadas. Los originales Llama y Qwen2.5 conservan 1/20 cada uno; Mistral, 19/20. La mediana local fue 64.146 s y Ollama informó 6.18 GB de asignación cargada, sin medir RAM física residente o disponible. Cambian arquitectura, muestreo, contexto y límite de salida: es un contraste exploratorio, sin Q_IA consolidada, igualdad de cómputo ni adopción automática.

La conexión chat se corrigió antes de P1, tras conservar un control generate sin pensamiento observable. Dos controles y veinte intentos locales adicionales, sin llamadas de API de pago. [Protocolo y ejecución](evaluation/experiment/QWEN3.md) · [Evidencia](evaluation/evidence/qwen3-reasoning.json).

Revisión en navegador real: selección, abstención por presupuesto, exclusión remota con datos sensibles, historial y descarga JSON comprobados. Se corrigió el servidor antiguo mediante reinicio. Una generación truncada Llama activó Qwen2.5 local y terminó correctamente. [Evidencia de interfaz](evaluation/evidence/interface-acceptance.json). No es una auditoría exhaustiva ni valida el catálogo sintético.

## Correcciones de privacidad y cierre del evaluador

La política v3 detecta domicilio, ingresos, correo ofuscado y claves Mistral. En los 36 casos conocidos: 20 TP, 4 FP, 12 TN, 0 FN; se conservan los resultados v2. Es regresión de desarrollo, no validación independiente. La afiliación sindical sin otra señal sigue sin cubrirse. Se verificó el bloqueo de un ingreso ficticio desde la interfaz, con etiqueta pública y permiso remoto. [Evidencia](evaluation/evidence/privacy-development-v3.json).

El control de Mistral como evaluador falló: tres llamadas, dos truncadas, cuatro de nueve controles ordinarios elegibles y cero respuestas P1 puntuadas. No se repite selectivamente ni se mezclan notas. Reserva tras esos controles 1,165824 € de 5 €, factura desconocida. [Control y límites](evaluation/evidence/mistral-quality-controls.json). Calidad consolidada, catálogo, coste defendible y P2/P3 siguen pendientes.

## Ejecución directa de los ocho modelos

En la interfaz, abrir **Ejecución directa**, elegir proveedor y modelo, escribir la solicitud y pulsar **Ejecutar modelo elegido**. Para remotos, marcar datos **Públicos** y autorizar el envío. El servidor aplica además las reglas locales de privacidad.

Disponibles en este equipo: Qwen3 8B, Gemma3, Llama3.2, Mistral local, Qwen2.5 y Llama3.1; remotos GPT-OSS 120B en Groq Free y Mistral Large 4. La lista local se obtiene de Ollama. Los perfiles remotos privados se leen por proveedor, sin cambiar el perfil WSM. No se descargan modelos ni se reinician cuotas o presupuestos.

Ocho controles literales completados: seis locales por API y dos remotos desde el navegador. Un ejemplo ficticio de ingresos fue bloqueado antes del envío remoto. Historial y descarga conservan metadatos; editar el formulario retira el resultado anterior. Son pruebas de integración ajenas a P1/P2/P3 y no acreditan calidad ni activan el catálogo empírico. Reserva Mistral actual: **1,214400 € de 5 €**, factura desconocida. Groq mantiene presupuesto 0 €. [Evidencia](evaluation/evidence/direct-execution.json).
