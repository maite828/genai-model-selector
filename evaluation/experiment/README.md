# P1 completo: materiales de caracterización, borrador

Preparado el 30/11/2026 con asistencia de IA. Contiene **100 solicitudes, veinte por familia**, con tres anclajes de cobertura, errores críticos y comprobaciones de formato por caso. No hay respuestas nuevas, valoraciones personales ni modelos congelados.

## Procedencia y alcance

Se conservan literalmente los enunciados y referencias de los 25 casos de `evaluation/calibration/cases.json`, con su hash de origen y exposición previa indicada. Los otros 75 son nuevos. La autorización de ejecución remota se desactiva para todo este borrador: el núcleo previsto usa dos generadores locales; no se cambian las cuotas ni la confirmación de Groq.

Las cinco familias son conocimiento contextual, razonamiento, código, resumen y redacción en español. Los casos de conocimiento aplican fichas proporcionadas: miden comprensión y aplicación de información cerrada, no cultura general ni conocimiento factual abierto. No extrapolar a todas las tareas de conocimiento. Las tareas de razonamiento tienen referencias JSON verificables; la rúbrica distingue solución, cobertura y formato. Las veinte funciones tienen fixtures predeclarados. Los resúmenes y textos se limitan a escenarios ficticios y no requieren investigación externa.

Las referencias se han redactado con asistencia de IA y requieren revisión. Tener nombres de grupo distintos y ningún prompt idéntico no acredita independencia semántica. Hay conceptos próximos dentro de P1 (por ejemplo, compresión/expansión de secuencias); deben revisarse y agruparse cuando corresponda. Las futuras P2/P3 no deben reutilizar esas mismas plantillas con números o nombres cambiados. No se han creado todavía sus enunciados ni se afirma que estén selladas.

## Preparación sin inferencias

Desde la raíz del repositorio:

```sh
.venv/bin/python evaluation/experiment/materials.py
.venv/bin/python evaluation/experiment/materials.py --prepare data/experiment/p1_materials_v1
```

La segunda orden requiere un directorio inexistente. Exporta solicitudes separadas de referencias, manifiesto con hashes, revisión de materiales y dos hojas de puntuación vacías. Las hojas tienen dos huecos de generador por caso, no son paquetes ciegos de respuestas. Los paquetes anonimizados se crearán después de capturar, con identificadores aleatorios y orden distinto por revisor.

Este material **no se conecta todavía a `calibration/capture.py`**: ese ejecutor está fijado al lote exploratorio de 25 y tres modelos. No cambiar su validador ni introducir aquí P2/P3 para forzar la captura. El siguiente incremento debe adaptar una captura local separada, con versiones fijadas, conservación de fallos y manifiesto, una vez resueltas las condiciones de inicio.

## Condiciones anteriores a la captura formal

1. Revisar los enunciados, referencias, fixtures y grupos semánticos; documentar autores y fecha reales. La preparación asistida no equivale a aprobación personal.
2. Completar y sellar P2/P3 por grupos antes de capturar formalmente, según el plan de cierre; fijar la submuestra operativa antes de resultados.
3. Fijar dos modelos por digest, versión de Ollama, analizador, opciones y política de salida comunes. No sustituir modelos por sus resultados en P3.
4. Congelar la rúbrica y el diseño real de revisión. Las puntuaciones propuestas por IA se guardan aparte, sin rellenar votos humanos.
5. Ejecutar 200 respuestas P1 con sus fallos, n real y procedencia. No reciclar 69 respuestas exploratorias como la captura formal de esta versión.

La exportación usa 512 tokens como previsión heredada del protocolo, no como política de salida ya validada. Debe fijarse antes de la captura formal. Los fixtures auxiliares no prueban corrección universal. No ejecutar código generado en la sesión personal; la integración con comprobación aislada de los nuevos contratos aún debe verificarse.

## Memoria

Texto preparado para incorporar al capítulo de evaluación:

> El material de caracterización se amplió a cien solicitudes sintéticas, veinte por cada una de las cinco familias. Se conservaron veinticinco casos previamente utilizados en desarrollo, identificando su exposición, y se añadieron setenta y cinco. Cada caso incluye referencias o anclajes de contenido, errores críticos y comprobaciones de formato; los contratos de código incorporan pruebas predeclaradas. Esta ampliación constituye material preparado, no resultados experimentales: están pendientes la revisión real de los materiales, la validación de grupos entre particiones, el sellado de P2/P3 y la fijación de la configuración antes de la captura formal. No se atribuyen a los autores las revisiones asistidas por IA.

No se ha modificado el Word vigente por la mera preparación de este paquete. El estado del cierre se registra por separado para no confundir materiales con evidencia de ejecución.
