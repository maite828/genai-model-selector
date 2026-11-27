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
