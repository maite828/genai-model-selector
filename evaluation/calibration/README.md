# P1: material inicial de calibracion

25 casos nuevos, cinco por familia, propuestos para la primera tanda de P1.
No son los veinte del piloto y no son la prueba final. Son escenarios publicos
ficticios preparados con asistencia de IA, pendientes de revision humana.

- [Casos y referencias](CASES.md).
- [Rubrica de correccion](RUBRIC.md).
- [Protocolo y separacion de particiones](PROTOCOL.md).
- `cases.json`: fuente estructurada; incluye criterios que nunca se envian al modelo.
- `prepare.py`: valida y prepara solicitudes, matriz y fichas vacias; sin red.

Desde la raiz del repositorio:

```sh
.venv/bin/python evaluation/calibration/prepare.py
```

Crea una carpeta nueva `data/calibration/prepared_.../`, ignorada por Git, con:

- `manifest.json`: estado preparado, cero respuestas y hashes de materiales.
- `requests.jsonl`: 25 solicitudes sin soluciones ni criterios de correccion.
- `RESTRINGIDO_execution_plan.json`: 75 asignaciones, tres modelos por caso,
  e identificadores aleatorios para la futura revision.
- `evaluacion_Maite/puntuaciones.csv` y `evaluacion_Arturo/puntuaciones.csv`:
  75 filas cada una, todas pendientes y sin identificar modelo ni tiempo.
- Copias de los materiales usados para reconstruir exactamente la preparacion.

Las fichas vacias no son una evaluacion realizada. Todavia hay que capturar las
respuestas y preparar los cuadernos anonimizados con ese contenido. No ejecutar
el consolidado del piloto, que espera otra estructura y veinte casos.

Cinco casos por familia sirven para descubrir problemas; no completan el objetivo
de P1 (100 casos) ni justifican puntuaciones definitivas. P2/P3 siguen reservadas,
sin enunciados preparados. Groq necesita al menos dos dias con el limite actual
para 25 intentos. Este comando no consume cuota ni usa la clave de Groq.

## Captura reanudable

`capture.py` verifica los hashes del material preparado y que las solicitudes
no incluyan las soluciones. Por defecto solo muestra el plan, sin leer claves:

```sh
.venv/bin/python evaluation/calibration/capture.py data/calibration/IDENTIFICADOR
```

Para ejecutar la captura exploratoria autorizada:

```sh
.venv/bin/python evaluation/calibration/capture.py data/calibration/IDENTIFICADOR --execute
```

Los modelos locales se capturan secuencialmente, agrupados por modelo para limitar
recargas. Groq usa una segunda secuencia con intervalos y el contador compartido.
Esto cambia el orden rotado propuesto en la preparacion: se registra como ejecucion
por bloques sin contrabalanceo. Los tiempos son descriptivos, no un ensayo causal
sobre hardware o modelo. No se ejecuta codigo generado ni se puntua automaticamente.

Cada resultado se guarda inmediatamente en `RESTRINGIDO_responses.jsonl`. El diario
escribe la intencion antes del envio y evita repetir un intento interrumpido. Un
resultado local incierto detiene las inferencias locales; requiere recuperacion
antes de seguir. No borrar el diario para reintentar ni tratar cuotas como fallos.
La reanudacion omite resultados ya registrados, incluidos los fallidos. No repite
respuestas malas para mejorar el promedio.

Si la cuota Free de hoy no permite terminar, se dejan casos pendientes. Reanudar
otro dia UTC con el mismo comando y los mismos materiales, software y configuracion:

```sh
.venv/bin/python evaluation/calibration/capture.py data/calibration/IDENTIFICADOR --models groq-free --execute
```

Los paquetes de revision se generan en subcarpetas nuevas de `review_snapshots/`,
sin sobrescribir fichas anteriores. Cada paquete contiene los mismos identificadores
anonimos para Maite y Arturo, en su orden independiente. Las salidas truncadas se
conservan si el proveedor devuelve texto; los datos desconocidos quedan pendientes.
`capture_manifest.json` indica progreso, fallos, versiones y el ultimo paquete.
El estado `finished` significa que hay resultado para las 75 asignaciones, no que
las 75 respuestas sean correctas ni que la revision humana este terminada.

## Primera captura parcial disponible

69/75 respuestas: Llama 25, Qwen 25, Groq 19. Faltan seis de Groq por cuota
diaria, sin aumentar el limite local de veinte. Las fichas siguen sin notas humanas.
Una respuesta con finalizacion correcta no implica contenido correcto.

El auditor auxiliar compara solamente las seis referencias JSON publicadas por
modelo, sin ejecutar codigo ni asignar Q:

```sh
.venv/bin/python evaluation/calibration/objective_checks.py data/calibration/IDENTIFICADOR
```

Conserva un informe restringido nuevo con hashes. En la primera captura hay 18
objetos validos y nueve coincidencias completas con referencia. No usar este
recuento como calidad global ni sustituir con el las dos valoraciones humanas.

## Revision asistida y pruebas reales de codigo

El paquete de Maite tiene una propuesta IA para las 69 respuestas disponibles,
con evidencias, Q calculada y 14 casos prioritarios. No se ha rellenado la ficha
humana original, no es un segundo revisor humano y no se ha validado como Maite.
Las seis respuestas pendientes siguen sin nota. Las fichas humanas originales de ambos integrantes no cambian.

`code_checks.py` ejecuta solamente las funciones revisadas en un contenedor Python
identificado por digest, sin red, montajes, credenciales del host ni escritura en
la raiz, con usuario sin privilegios y limites de recursos. Comprueba las pruebas
originales y observaciones de no mutacion/objeto nuevo exigidas por el enunciado.
En esta captura: 84/93 fixtures superados; 11/15 respuestas pasan todas las
comprobaciones realizadas. No es una prueba exhaustiva ni una garantia general.

```sh
docker pull python:3.12-slim
.venv/bin/python evaluation/calibration/code_checks.py data/calibration/IDENTIFICADOR
```

`review_assist.py` no genera notas subjetivas por si mismo: valida y exporta
anotaciones IA identificadas guardadas en el directorio restringido. Conserva
las fichas humanas, comprueba su integridad y produce un paquete separado.
Las notas abiertas son propuestas razonadas de IA, no resultados de un algoritmo
de correccion exacta ni juicio humano. La validacion de Maite y la comparacion
con Arturo quedan pendientes y la ayuda debe declararse en la metodologia.

## Texto metodologico y cierre de consistencia

[Nota metodologica propuesta](ASSISTED_EVALUATION_METHOD.md): describe la evaluacion
asistida realmente realizada y sus limites, manteniendo separada la validacion
humana pendiente. El cierre contrasta los 75 identificadores, recalcula 69
propuestas, deja seis filas sin nota y verifica las evidencias de los 93 fixtures
contra los casos originales. Los hashes y las fichas humanas se contrastan con
los paquetes previos. La coherencia tecnica no acredita todos los juicios
subjetivos ni convierte la asistencia en doble revision humana o consenso.

## Revision adicional destinada a Arturo

El exportador admite `--reviewer Arturo` (por defecto, Maite). Selecciona las
anotaciones IA del destinatario y exporta un paquete separado con campos de
validacion pendientes, sin completar ninguna ficha humana.

La pasada adicional de Arturo revisa las mismas 69 respuestas y las propuestas
IA previas, con el mismo asistente y contexto. Incluye cinco ajustes razonados y
17 casos prioritarios; las seis capturas pendientes siguen sin nota. Reutiliza
los resultados objetivos originales tras comprobar los hashes del codigo.
No es una segunda muestra, una revision humana independiente ni consenso.
No se calculan estadisticas de acuerdo entre estas dos propuestas IA.
