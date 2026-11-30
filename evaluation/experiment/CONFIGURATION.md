# Configuración técnica de la caracterización local

Configuración vigente v3, revisada el 30/11/2026. Archivo: `local-protocol.json`. No sustituye la revisión de materiales ni congela por sí sola todo el experimento.

## Parámetros fijados

| Elemento | Valor |
| --- | --- |
| Servicio observado | Ollama 0.30.10, solo `127.0.0.1:11434` |
| Generador A | Llama 3.2, 3.2B, Q4_K_M, digest `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72` |
| Generador B | Qwen 2.5, 7.6B, Q4_K_M, digest `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e` |
| Contexto / salida máxima solicitados | 4096 / 512 tokens |
| Temperatura / semilla solicitadas | 0 / 42 |
| API y formato | `/api/generate`; JSON solo si el caso exige objeto JSON; sin esquemas con soluciones |
| Mensaje de sistema personalizado | Ninguno; plantilla/sistema/parámetros del modelo identificados por hash |
| Conservación solicitada del modelo cargado | `keep_alive=5m`; no garantiza residencia real |
| Calentamientos adicionales | Ninguno; registrar carga y tiempos disponibles |
| Caracterización prevista | Un intento por asignación, sin fallback ni repetición selectiva, límite total de 120 s por intento |
| Orden previsto | Casos por identificador; A/B y B/A alternados entre casos |

Los digests y hashes de plantillas observados coinciden con la inspección actual; no se han vuelto a descargar ni sustituido pesos. La integridad completa de pesos se auditó previamente, no se vuelve a afirmar como una lectura completa nueva. No se seleccionó Gemma por sus puntuaciones de desarrollo. Las opciones se eligieron antes de respuestas formales de P1/P2/P3 y mantienen la política usada en desarrollo.

El límite de 120 segundos pertenece a la captura directa de caracterización. La aplicación mantiene su recuperación independiente: 90 segundos por intento y 180 de pared, con sus restricciones. No se ha modificado esa política. El capturador formal deberá aplicar el límite completo, registrar intención antes de enviar, conservar resultados inválidos/truncados y detenerse ante un intento interrumpido de resultado desconocido; el capturador actual está en `capture.py` y aplica estas condiciones.

La preparación original contenía 200 entradas. El lote actual ya registra 200 intentos con sus resultados; el resumen `evaluation/evidence/p1-capture.json` distingue finalización, invalidez y truncamiento. El orden equilibra qué modelo va primero (50 casos cada uno); no es aleatorización ni controla temperatura, carga o efectos de mantener ambos modelos residentes. Los tiempos de carga no se presentarán como tiempo puro de inferencia. Una semilla y temperatura fijas no garantizan texto idéntico entre plataformas o versiones.

## Analizador y alcance operativo

Se identifica como referencia el analizador local Qwen 2.5 con política de cinco pasos, ocho llamadas de herramientas, 120 segundos y 256 tokens de salida, familia declarada. Se registra el hash de `agent.py`. El analizador no se invoca en la caracterización directa: P1 necesita observar ambos generadores, no solo la elección del selector. Esto no acredita aún su validación operativa ni congela el catálogo, la normalización o los comparadores de P3.

## Preparación y comprobación

```sh
.venv/bin/python evaluation/experiment/configuration.py --observe
.venv/bin/python evaluation/experiment/configuration.py --observe --prepare data/experiment/p1_prepared --snapshot data/experiment/current
```

La primera orden solo consulta metadatos locales (version/tags/show). La segunda exige una carpeta nueva; la copia indicada ya existe tras este incremento y no debe sobrescribirse. No hay opción `--execute`. Se comprueba la configuración, los hashes de material/rúbrica y la concordancia de los compromisos local y público. Se leen bytes de P2/P3 para verificar sus hashes, sin cargar sus casos ni exportar sus enunciados.

Se exportan una copia de P1, rúbrica, configuración, observación de metadatos, manifiesto y 200 solicitudes. Las soluciones solo están en el material de referencia, nunca añadidas al payload de generación. La preparación por sí sola mantiene `formal_execution_allowed=false`; el preflight con registro técnico válido puede habilitar captura bajo el método objetivo/IA. No se infiere revisión humana ni aprobación académica.

## Nota preparada para la memoria

> Se fijó una configuración técnica de caracterización para dos generadores locales, identificando sus digests, cuantización, versión de Ollama y huellas de plantilla, sistema y parámetros. Se mantuvo un contexto solicitado de 4096 tokens y una salida máxima de 512, con temperatura cero y semilla 42. Se prepararon doscientas asignaciones P1 con orden alternado de los generadores y sin referencias de solución en las solicitudes. Esta preparación no constituye ejecución experimental: permanecen pendientes la evaluación de respuestas bajo el método objetivo/IA. Las verificaciones actuales consultan únicamente metadatos y no acreditan por sí solas privacidad integral, igualdad térmica ni determinismo del texto generado.

El Word vigente no se ha modificado en este incremento.


## Capturador P1 vigente

`capture.py` conecta la preparación con Ollama. El modo predeterminado solo comprueba archivos y muestra las asignaciones pendientes, sin red:

```sh
.venv/bin/python evaluation/experiment/capture.py data/experiment/p1_prepared
```

Para probar la integración con un literal público fijo se usa una carpeta nueva:

```sh
.venv/bin/python evaluation/experiment/capture.py data/experiment/control_nuevo --smoke
```

Esta segunda orden sí genera dos respuestas locales. No usa solicitudes P1/P2/P3 ni suma resultados al núcleo de 430. Ya se ejecutó una vez con ambos modelos y ambas referencias coincidieron. No hace falta repetirla como evaluación de calidad.

La captura requiere `--execute`, la copia local de particiones y un registro técnico del método objetivo/IA:

```sh
.venv/bin/python evaluation/experiment/capture.py data/experiment/p1_prepared --execute --snapshot data/experiment/current --method-record data/experiment/method-record.json --limit 200
```

El registro `method-record.json` se genera con `method.py` después de comprobar las evidencias reales. Vincula datos, rúbrica, configuración, método, cálculos y control del juez por hash. No contiene declaraciones de Maite/Arturo ni aprobación académica. El método vigente sustituye las revisiones personales por comprobaciones objetivas y asistencia de IA, con las limitaciones de METHOD.md.

```sh
.venv/bin/python evaluation/experiment/method.py data/experiment/method-record.json
.venv/bin/python evaluation/experiment/capture.py data/experiment/p1_prepared --method-record data/experiment/method-record.json --snapshot data/experiment/current
```

La primera orden requiere un archivo nuevo (ya existe la copia vigente); la segunda valida sin inferencias. El control del juez conservó 18 salidas válidas, 12/12 clases correctas y estabilidad en 5/6 repeticiones; ese fallo se informa y no se reintenta selectivamente. No es acuerdo humano ni validación general de calidad.

La ejecución formal conserva un recibo inicial con método, commit, hash de código y versiones de bibliotecas. Cada intento escribe primero una intención sincronizada a disco y después un resultado con texto, finalización, motivos, tokens, tiempos y observaciones de recursos. Las observaciones de memoria del capturador excluyen el proceso externo Ollama y no miden energía. Q_IA no evaluada, energía, emisiones y coste completo no medidos quedan desconocidos.

Los errores de formato y truncamientos se conservan; no se reintentan para mejorar la nota. Se verifican versión, digest, plantilla y origen local antes y después de cada generación. Hay un límite total de 120 segundos sobre la petición, incluida carga y recepción. No equivale a cancelar físicamente una inferencia remota al proceso Python.

Un resultado incierto, una interrupción o un cambio de metadatos deja una marca local que bloquea nuevas capturas, incluso en otra carpeta, hasta una recuperación manual documentada. No borrar esa marca para repetir intentos. La reanudación normal solo procesa asignaciones todavía no intentadas y exige los mismos materiales, código y registro técnico. Los manifiestos de preparación anteriores se conservan intactos; sus pendientes describen el software de aquel momento, no borran la implementación posterior.

El capturador es síncrono, para Terminal en macOS/Linux (usa señales POSIX y bloqueo de archivos); no se integra como tarea de un hilo web ni se afirma portabilidad a Windows. No ejecuta código generado, no puntúa respuestas y no ofrece una ruta de ejecución para P2/P3.

Nota adicional para la memoria: se implementó el capturador de caracterización P1 con registro de intención y resultado, comprobación de metadatos antes/después y reanudación sin repetición selectiva. La integración real se comprobó con dos controles literales públicos, uno por generador, ambos correctos. Esos controles se contabilizan aparte y no sustituyen ninguna de las 200 respuestas formales previstas. No se programan revisiones personales; la aceptación académica del cambio de método no está afirmada.

## Revisión de materiales incorporada

La rúbrica v3 conserva la corrección de la cobertura de los objetos JSON: cuenta campos entregados, sin exigir pasos intermedios fuera del formato solicitado. Se comprobaron los 41 objetos de referencia para asegurar que una salida conforme puede alcanzar cobertura completa; esto no comprueba su veracidad matemática ni asigna Q humana. Se sustituyeron seis casos próximos por fuente o mecanismo en P2/P3, sin consultar respuestas ni cambiar los parámetros de generación. El registro de 194 grupos propuestos cubre las 200 solicitudes y documenta relaciones dentro de P1; no acredita independencia semántica validada ni dificultad comparable.

Las preparaciones anteriores sin ejecuciones se retiraron de la carpeta activa. Solo se usan `data/experiment/current` y `data/experiment/p1_prepared`; el capturador rechaza la configuración antigua. Los dos controles locales publicados pertenecen al código/configuración anterior y se conservan como evidencia histórica de integración, no como una nueva prueba de los materiales revisados.
