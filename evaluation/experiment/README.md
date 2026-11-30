# P1 de caracterización y captura local

Preparado el 30/11/2026 con asistencia de IA. Contiene **100 solicitudes, veinte por familia**, con tres anclajes de cobertura, errores críticos y comprobaciones de formato por caso. La captura local actual tiene 200 resultados, separados de sus controles y de los antecedentes exploratorios. Los generadores están fijados por configuración; no hay valoraciones personales.

## Procedencia y alcance

Se conservan literalmente los enunciados y referencias de los 25 casos de `sources/p1-seed.json`, con su hash de origen y exposición previa indicada. Los otros 75 son nuevos. La autorización de ejecución remota se desactiva para todo este borrador: el núcleo previsto usa dos generadores locales; no se cambian las cuotas ni la confirmación de Groq.

Las cinco familias son conocimiento contextual, razonamiento, código, resumen y redacción en español. Los casos de conocimiento aplican fichas proporcionadas: miden comprensión y aplicación de información cerrada, no cultura general ni conocimiento factual abierto. No extrapolar a todas las tareas de conocimiento. Las tareas de razonamiento tienen referencias JSON verificables; la rúbrica distingue solución, cobertura y formato. Las veinte funciones tienen fixtures predeclarados. Los resúmenes y textos se limitan a escenarios ficticios y no requieren investigación externa.

Las referencias se han redactado con asistencia de IA y se revisan mediante comprobaciones objetivas y asistencia de IA. La revisión técnica actual está en `evaluation/evidence/materials-review.json`; no acredita validación humana independiente. Tener nombres de grupo distintos y ningún prompt idéntico no acredita independencia semántica. Hay conceptos próximos dentro de P1 (por ejemplo, compresión/expansión de secuencias); deben revisarse y agruparse cuando corresponda. Las futuras P2/P3 no deben reutilizar esas mismas plantillas con números o nombres cambiados. Sus enunciados ya existen en la copia local registrada por hash; la independencia semántica continúa sin validación humana y el protocolo se fija mediante evidencias técnicas.

## Preparación sin inferencias

Desde la raíz del repositorio:

```sh
.venv/bin/python evaluation/experiment/materials.py
.venv/bin/python evaluation/experiment/materials.py --prepare data/experiment/p1_review_packet
```

La segunda orden requiere un directorio inexistente. Exporta solicitudes separadas de referencias, manifiesto con hashes, revisión de materiales y una hoja de puntuación IA vacía. Las hojas tienen dos huecos de generador por caso, no son paquetes ciegos de respuestas. Los paquetes anonimizados se crearán después de capturar, con identificadores sin nombres de modelo para la evaluación por IA.

La captura formal P1 se completó con 200 resultados conservados; su estado y límites están en `evaluation/evidence/p1-capture.json`. El capturador P1 existe en `capture.py` y sus controles locales se contabilizan aparte. Los ejecutores exploratorios se retiraron del árbol actual y se conservan en el historial; este material no debe introducirse en ellos para forzar una captura. La configuración vigente y las 200 asignaciones previstas se describen en [CONFIGURATION.md](CONFIGURATION.md).

## Condiciones para la captura

El procedimiento vigente está en METHOD.md. No se exigen dos revisiones personales. Se comprueban estructura, referencias, grupos declarados, hashes y controles del juez mediante `method.py`; el recibo técnico no inventa aprobación humana o académica. La captura P1 utiliza el modelo y opciones fijados y conserva fallos. Las respuestas no reciben notas hasta que se evalúan con evidencia; las interpretativas se denominan Q_IA.

El código generado P1 ya se ha probado con `code_checks.py` en aislamiento: 106/121 fixtures Llama y 120/121 Qwen, sin reparar respuestas. La agrupación semántica asistida y la calibración pequeña del juez no validan independencia, dificultad equivalente ni preferencias humanas. El experimento mantiene todos esos límites explícitos.

## Resumir la captura sin asignar calidad

Al terminar el proceso, el resumen de lectura puede generarse en una carpeta nueva:

```sh
.venv/bin/python evaluation/experiment/summarize.py data/experiment/p1_prepared --output data/experiment/p1_analysis
```

Comprueba el manifiesto y el diario, rechaza intentos duplicados y conserva resultados inciertos o inválidos. Separa asignaciones previstas, resultados, finalización técnica, texto, truncamientos, tiempos de pared y carga. Informa por generador, familia y exposición previa. Los valores JSON se comparan con tolerancia numérica absoluta 1e-9, sin tolerancia relativa, y tipos estrictos; una cadena distinta no se etiqueta automáticamente como error semántico. Completitud estructural y coincidencia con la referencia son métricas separadas, sin Q_IA.

La memoria instalada, el RSS del capturador y la RAM disponible son observaciones diferentes: el RSS excluye Ollama y en macOS no se deduce memoria disponible de vm_stat. La energía y el coste sin medición permanecen desconocidos. Las comprobaciones por asignación quedan fuera de Git; solo se publica un resumen agregado con hashes. No ejecuta código generado ni cambia el catálogo.

## Memoria

Texto preparado para incorporar al capítulo de evaluación:

> Se capturaron las doscientas asignaciones de cien solicitudes P1 y se declararon las particiones P2/P3, todavía sin inferir. La evaluación adopta comprobaciones objetivas y asistencia de IA en lugar de dos revisiones personales. La rúbrica y las referencias se identifican por hash; no se atribuyen a los estudiantes puntuaciones de la IA ni se afirma consenso humano. El código generado se comprobó con los fixtures originales en aislamiento; la calidad interpretativa se denomina Q_IA, con controles y límites declarados.

La implementación posterior al protocolo de captura, los diagnósticos locales no superados y el contraste Groq están en [CORRECTIONS.md](CORRECTIONS.md). El ensayo no cambia los materiales ni la política operativa del lote original.
