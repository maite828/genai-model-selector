# GenAI Model Selector

Prototipo del TFM grupal de Luz Maite Echeverry y Arturo Torres: selección de modelos generativos con restricciones de privacidad y criterios de calidad, coste y sostenibilidad.

## Ejecutar

Requisitos: Git, Python 3.14 y Node.js 22 con npm. El entorno local verificado utiliza Python 3.14.5; otras versiones no se dan por comprobadas.

```sh
git clone https://github.com/maite828/genai-model-selector.git
cd genai-model-selector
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

Tres roles locales sobre Qwen2.5, con contextos separados: analista, coordinador operativo y coordinador de evaluación. El modelo elige herramientas dentro de límites; WSM, privacidad, presupuesto y validación de formato son servicios deterministas. Historial y descarga conservan metadatos sin solicitud ni respuesta.

**Los lanzadores oficiales activan el [catálogo operativo P1](config/catalogue.empirical.json).** Usa las [200 notas con procedencia](evaluation/evidence/p1-quality-ledger.json), veinte por familia y generador, con tamaños e intervalos descriptivos. Q_IA procede de comprobaciones y evaluación asistida por IA, sin revisión humana independiente. El coste es estimado con 20 W y 6.000 horas activas; las emisiones siguen desconocidas. El [recibo de activación](evaluation/evidence/catalogue-activation.json) vincula las fuentes. P2 se habilitó posteriormente con su protocolo propio; P3 tiene un [recibo separado verificado](evaluation/evidence/p3-release.json). El arranque directo con uvicorn conserva el catálogo de demostración salvo que se indique TFM_CATALOG_PATH.

Mistral Large 4 y Groq Free están integrados. Mistral está **sin límite total configurado** desde el 01/12/2026 por autorización expresa. Las reservas previas (4,894032 € al cambiar la política) y el mismo contador se conservan; el coste facturado es desconocido. [Registro del cambio](evaluation/evidence/mistral-budget-policy.json). Groq conserva presupuesto 0 €. [Protocolo del juez y resultados](evaluation/experiment/MISTRAL_QUALITY.md). No se reinician cuotas ni se repiten llamadas selectivamente.

Calidad P1 consolidada. Catálogo operativo y costes aproximados integrados. Revisión técnica de instalación, trazas y uso completada dentro del alcance documentado. Paquete privado de revisión preparado y restaurado; [comprobación](evaluation/evidence/delivery-package.json). La evaluación de privacidad con casos nuevos y la medición ambiental comparable siguen abiertas. P2 se capturó bajo [protocolo previo](evaluation/experiment/P2.md): [50/50 respuestas completas, sin truncamientos](evaluation/evidence/p2-capture.json), con 49 notas válidas y una desconocida. El [diagnóstico y límites registrados](evaluation/evidence/p2-quality.json) excluyen razonamiento y redacción antes de P3; las referencias P1 no se reajustan. P3 está liberada con el ajuste fijado: [150/150 respuestas completas](evaluation/evidence/p3-progress.json), con 147 notas y 3 desconocidas; ninguna captura pendiente. El núcleo tiene hasta 430 posiciones previstas; las abstenciones operativas no generan llamadas. El sensor estima CPU/GPU/ANE; no mide electricidad de enchufe ni acredita emisiones comparables.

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
| `agent_workflow_runtime.py`, `evaluation_agent.py` | Coordinadores actuales; `agent_workflow.py` conserva la fuente histórica del experimento |
| `execution.py`, `external.py`, `privacy.py` | Ejecución y controles |
| `catalogue.py`, `resources.py`, `costing.py`, `energy.py`, `verification.py` | Catálogo, métricas y validación de salidas |
| `src/`, `index.html` | Interfaz |
| `config/` | Demostración y plantillas sin credenciales |
| `evaluation/experiment/` | Materiales, configuración y herramientas vigentes |
| `evaluation/privacy/`, `evaluation/energy/` | Comprobaciones de privacidad e instrumentación |
| `evaluation/evidence/` | Evidencias mínimas del estado actual |
| `evaluation/closure/plan.json` | Compromisos pendientes de cierre |
| `test_*.py` | Pruebas de la aplicación |

## Usar la interfaz

**Resolver:** introducir la solicitud y pulsar «Resolver con agentes». Las preferencias y la comparación sin generar quedan en Opciones avanzadas. La salida inicial de la interfaz es 2048 tokens y se muestra antes de ejecutar; puede ajustarse sin cambiar los protocolos experimentales. Un corte de salida se muestra como respuesta incompleta, con su causa y el intento registrado. El modo empírico se abstiene si faltan métricas admisibles. Con el lanzador oficial se usan las referencias P1 sin activar una demostración. La opción de demostración solo aparece cuando el catálogo activo permite perfiles sintéticos. Los otros destinos se inspeccionan, pero no reciben puntuaciones ficticias para incorporarlos. Q_IA se muestra entre 0 y 1 y no representa una probabilidad de acierto. La respuesta aparece arriba, con listas, negritas, código y «Copiar respuesta». La selección y las trazas quedan plegadas; el progreso muestra etapas reales. «Generación terminada» acredita terminación y formato, con «Contenido no validado» explícito. [Comprobación de interfaz](evaluation/evidence/interface-usability.json) · [Flujo agéntico](evaluation/evidence/agent-workflow.json).

**Probar modelo:** elegir proveedor y modelo y pulsar «Ejecutar modelo elegido». Seis locales instalados: Qwen3 8B, Gemma3, Llama3.2, Mistral, Qwen2.5 y Llama3.1; remotos GPT-OSS 120B en Groq Free y Mistral Large 4. Para remotos, marcar datos públicos y autorizar envío; siguen aplicándose las reglas locales de privacidad. Los perfiles privados se leen por proveedor, sin cambiar el perfil WSM. Ocho controles previos acreditan integración, no calidad. [Evidencia](evaluation/evidence/direct-execution.json).

**Evaluación:** muestra los recuentos al abrirla sin ejecutar modelos. Revisar y avanzar audita hashes y registros: código 40/40, razonamiento 40/40 y abiertas 120/120. La calidad seleccionada se consulta sin repetir llamadas de pago. La captura por fases exige costes defendibles, catálogo empírico y protocolo final congelado; P2 tiene 50 respuestas examinadas, 49 notas y una desconocida; muestra las dos familias excluidas y los límites registrados. P3 está liberada: 150/150 capturadas; 147 con nota y 3 sin nota. Comparación descriptiva y pasada técnica P3-op completas. El agente usa el nuevo ejecutor experimental, con un máximo de diez asignaciones nuevas por lote. [Captura actual](evaluation/evidence/p3-progress.json) · [Agente de evaluación](evaluation/evidence/evaluation-agent.json).

## Comprobar y reproducir

```sh
.venv/bin/python -m unittest -q
.venv/bin/python -m unittest discover -s evaluation/experiment -q
.venv/bin/python -m unittest discover -s evaluation/privacy -q
node --test tests/*.test.js
npm run build
```

**468 pruebas locales superadas** en f221b28: 198 Python de aplicación/utilidades, 242 experimentales, ocho del arnés de privacidad y 20 de interfaz; interfaz compilada. Las pruebas no ejecutan inferencias reales. [CI satisfactoria del código f221b28](https://github.com/maite828/genai-model-selector/actions/runs/47217091086).

[Cobertura del corte histórico 50d6d91](evaluation/evidence/python-coverage.json): 1738/2024 líneas (85,87 %) y 527/746 ramas (70,64 %) en 23 módulos de raíz. Excluye navegador, herramientas de evaluación e inferencia real; no mide suficiencia de las aserciones. Para repetir, instalar `requirements.qa.txt` y ejecutar `python evaluation/measure_coverage.py --output data/qa/nueva-medicion`.

[Memoria actualizada](evaluation/evidence/thesis.json): 94 páginas, estilos UNIR conservados y 98 entradas de índices contrastadas. El Word, claves, respuestas, bases y materiales completos P2/P3 son privados y permanecen fuera de Git.

La [configuración P1](evaluation/experiment/CONFIGURATION.md#capturador-p1-vigente), el [método](evaluation/experiment/METHOD.md) y la [valoración](evaluation/experiment/GRADING.md) describen preparación y procedencia. Por defecto, las herramientas comprueban preparación sin red; generar exige activación expresa. No se debe repetir el P1 ya capturado. Las extensiones [Mistral](evaluation/experiment/MISTRAL.md) y [Qwen3](evaluation/experiment/QWEN3.md) permanecen separadas del núcleo; no se adoptan por una comparación desigual de cómputo.

Los diagnósticos y controles fallidos se conservan en [CORRECTIONS.md](evaluation/experiment/CORRECTIONS.md), los protocolos y el historial. El [estado de requisitos](docs/STATUS.md) y el [plan de cierre](evaluation/closure/plan.json) son las referencias vigentes; se ha retirado la narración histórica duplicada de este README.

[Corrección del límite interactivo](evaluation/evidence/output-limit-fix.json): el ejemplo que se cortó en 512 tokens terminó con 616 tras elevar la salida inicial a 2048. Acredita terminación y formato; no calidad semántica ni cumplimiento de toda instrucción de redacción.

[Coste local aproximado](evaluation/experiment/COSTS.md): 20 W de referencia, 6.000 horas activas, precio declarado y tarifa histórica; nueve escenarios sobre los 200 tiempos originales sin nuevas inferencias. El catálogo operativo vincula las 200 notas y las tasas estimadas a los digests originales; una versión distinta se bloquea antes de generar. [Resultado y límites](evaluation/evidence/local-cost-scenarios.json). No son consumo AC medido ni ahorro real confirmado.

P3: [valoración objetivo/IA](evaluation/evidence/p3-quality.json) y [comparación emparejada](evaluation/evidence/p3-comparison.json), sin regeneraciones. WSM/B1 coinciden en 45 destinos Qwen y 30 abstenciones; no hay ahorro por selección frente a B1. Un caso de código permanece sin nota por la falta de bin en el entorno fijado. Las notas desconocidas no se imputan a cero. [Procedimiento](evaluation/experiment/P3_QUALITY.md).

[P3-op](evaluation/evidence/p3-op.json): 30 registros, 12 abstenciones sin generar y 18 ejecuciones locales completas, formato válido y cero truncamientos o reintentos. [Procedimiento y alcance](evaluation/experiment/P3_OP.md): adaptador experimental LangGraph sobre selección fijada y despacho local; excluye roles LLM opcionales y recorrido HTTP. Las 18 respuestas nuevas no heredan notas de P3. La vista Evaluación muestra los recuentos sin generar. Sin caché de respuestas en el adaptador; la caché interna de Ollama no se controla. Núcleo registrado: 418 respuestas y 12 abstenciones.

[Protección de entrada v4](evaluation/privacy/RUNTIME.md): aplicada en las API de selección, ejecución directa y coordinación; eleva a sensible una etiqueta pública ante señales protegidas y distingue ambas etiquetas en la traza. La [batería nueva v3](evaluation/evidence/privacy-prospective.json) conservó 16 FN/32 positivos; la [prueba nueva v4](evaluation/evidence/privacy-runtime.json) obtuvo 16 TP, 0 FN, 2 FP y 14 TN. Este diagnóstico inicial no era una validación humana/externa ni acredita exactitud general. La revisión individual posterior se documenta por separado. Las fuentes y resultados del núcleo conservan v3. La contención de red acreditada pertenece a un Ollama hijo de prueba; no al servidor ordinario ni a todo el Mac.

Aceptación técnica de agentes: [pasada v1](evaluation/evidence/agent-acceptance.json) con 5/7 recorridos y dos fallos retenidos; [runtime v2](evaluation/evidence/agent-acceptance-v2.json) con 5/5 recorridos tras salvaguardas de vista previa y fuente ausente. Ocho fallos simulados superados en cada versión. Coordinador de evaluación real con P1: ready; acción de captura sustituida por lectura sin efectos. Sin pago ni cambios del núcleo. [Método y límites](evaluation/acceptance/FOLLOWUP.md). La comprobación de requisitos se identifica como regla programada, sin inferencia del analista. Precisión general, validación independiente, usabilidad con personas y captura real en ese control no acreditadas.

En una copia pública nueva no están los diarios privados P1/P2/P3: la vista Evaluación devuelve progreso incompleto o sin notas verificadas; los resúmenes privados de captura no se dan por disponibles. Eso no impide usar el catálogo P1 público y el selector. La disponibilidad de modelos requiere Ollama y los digests originales; otras versiones no heredan la caracterización. El comando de instalación no descarga modelos ni utiliza claves.

Revisión técnica actual: [360 decisiones y doce trazas](evaluation/evidence/software-review.json), [ocho controles de navegador](evaluation/evidence/browser-software-review.json) y [clon público limpio](evaluation/evidence/clean-install.json). La instalación completó siete controles; el arnés rechazó inicialmente la respuesta HTTP 200 al esperar 409 sin diarios privados. El [seguimiento](evaluation/evidence/clean-install-followup.json) conserva ese rechazo y verifica correctamente progreso incompleto y cero notas verificadas. No se repitió la instalación ni se generaron respuestas. Cobertura f221b28: [2006/2362 líneas (84,93 %) y 605/882 ramas (68,59 %), 26 módulos](evaluation/evidence/python-coverage-runtime.json). No son SUS, auditoría exhaustiva de accesibilidad ni instalación en una segunda máquina.

## Datos locales y conservación

La aplicación sirve únicamente en loopback y exige el token de sesión para escribir. El historial conserva metadatos de decisiones en SQLite, sin solicitud ni respuesta; muestra las últimas 100 entradas, pero ese límite no borra filas antiguas. No hay caducidad automática: se conservan hasta que se usa «Borrar historial». Esa acción elimina las decisiones de la tabla, sin prometer borrado seguro del disco; mantiene el registro de UUID que evita repetir ejecuciones. Los contadores de presupuesto, las claves locales y los originales experimentales se guardan aparte y no se borran desde el historial. No se añaden al repositorio público. La ausencia de texto no garantiza anonimización de los metadatos.

[Sensibilidad de pesos posterior a P3](evaluation/evidence/posthoc-weights.json): once pesos y 825 decisiones hipotéticas sobre las 75 solicitudes originales. El perfil 0,5/0,5 reproduce todas las decisiones; en la malla cambia el ganador entre 0,4 y 0,5 de calidad. Treinta abstenciones permanecen. Sin nuevas inferencias, reajuste de calidad ni adopción de otro perfil. [Alcance](evaluation/acceptance/POSTHOC_WEIGHTS.md).

Revisión individual de etiquetas de privacidad recibida el 7 de diciembre: [resultado](evaluation/evidence/privacy-human-review.json) y [reconciliación de originales](evaluation/evidence/privacy-human-review-audit.json). Una revisión de 32 casos, sin indecidibles, coincide con las 32 etiquetas iniciales. Frente a ella, v4 conserva TP 16 / FN 0 / FP 2 / TN 14, sensibilidad 16/16 y precisión 16/18. Las condiciones de no participación, desconocimiento de etiquetas/resultados y ausencia de asistencia de IA son autodeclaradas; la herramienta no verifica identidad o independencia efectiva. No hay un conjunto nuevo, acuerdo entre dos revisores ni validación global del transporte. El archivo y sus justificaciones permanecen privados. [Procedimiento](evaluation/privacy/INDEPENDENT_REVIEW.md) y [auditor de solo lectura](evaluation/privacy/review_label_result.py). [Extensibilidad revisada y límites](docs/EXTENSIBILITY.md).

[Captura de transporte corregida v2](evaluation/privacy/PACKET_TRANSPORT_V2.md): lanzador vigente `evaluation/privacy/network_probe_v2.command` para Terminal de macOS. El [fallo del primer lanzador](evaluation/evidence/privacy-packet-launcher-failure.json) se conserva: macOS denegó ejecutar sudo dentro del aislamiento antes de iniciar servicios o inferencias. El controlador v2 inicia el capturador fuera del aislamiento y añade el perfil original por separado a API y Ollama. El [preflight v2](evaluation/evidence/privacy-packet-v2-preflight.json) registra 21 pruebas locales, frontera de permisos real y doce controles HTTP correctos con ambos servicios de usuario; cero generaciones y sin captura en esa comprobación previa. El controlador dispone de guarda Python, que no equivale a contención de SO. La [observación real v2](evaluation/evidence/privacy-packet-v2-transport.json) está completada y [reconciliada con los originales](evaluation/evidence/privacy-packet-v2-audit.json): 1.049 registros atribuidos, todos loopback y cero descartes declarados; ocho bloqueos, dos controles públicos locales, dos selecciones y dos generaciones internas. Son dos llamadas locales adicionales fuera del núcleo, sin pago ni notas semánticas. El protocolo iniciado no debe repetirse. No valida toda la máquina ni el entorno ordinario sin contención.

[Corpus público complementario](evaluation/complementary/ARTURO_CORPUS.md): 315 preguntas con particiones propias, separadas del núcleo. [Auditoría](evaluation/evidence/arturo-corpus.json) sin inferencias: 40 soluciones de referencia superaron 122 comprobaciones aisladas; diagnóstico v4 sobre 120 casos con etiquetas suministradas, TP 60 / FN 0 / FP 4 / TN 56. No constituye validación independiente ni cambia P1/P2/P3/P3-op. Los originales permanecen privados; el acuerdo kappa declarado no está verificado.

En la interfaz, **Evaluación → Corpus complementario** permite consultar el resumen documentado de 315 preguntas, el diagnóstico de privacidad de 120 casos y la calibración de 40 soluciones de referencia. «Ver resultados y metodología» abre el detalle; «Descargar resumen del corpus» exporta el JSON documentado, separado del experimento principal. [Verificación de interfaz](evaluation/evidence/corpus-interface.json): 25 comprobaciones JavaScript, build, escritorio y móvil de 375 píxeles, y descarga local en Chrome.

La última pestaña es **Guía de uso**: pasos de Resolver, Probar modelo, Modelos, Historial y Evaluación, accesos a cada pantalla, glosario y ayuda ante fallos. «Generar respuesta» y «Comparar sin generar» se muestran por separado; «Actualizar resultados» solo consulta registros. [Revisión actual de interfaz](evaluation/evidence/interface-usability.json): 28 comprobaciones JavaScript y build; seis pestañas en móvil de 375 px, navegación legible a 768 px y control local completo con copia y descarga contrastada con SQLite. [Capturas vigentes](docs/screenshots/) incorporadas a la memoria privada en las figuras 7–9. Un generador y nueve rondas locales de coordinación de este control quedan fuera del núcleo; no hubo llamadas de pago ni estudio SUS.

[Cierre económico por estimación](evaluation/evidence/energy-estimation-scope.json): nueve escenarios sobre 200 tiempos P1, sin medición AC prevista para esta entrega. Se mantienen los costes estimados del catálogo; emisiones desconocidas y H2 no evaluable. [Fórmulas, resultados y frontera](evaluation/experiment/COSTS.md).
