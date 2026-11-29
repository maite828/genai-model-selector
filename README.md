# Selector TFM: prototipo 0.3

Implementacion local funcional del selector multicriterio de Echeverry y Torres.
No es un sistema productivo ni constituye evidencia experimental del TFM.

Repositorio: https://github.com/maite828/genai-model-selector

## Inicio

Desde esta carpeta, con Python 3.11 o posterior y Node.js:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.lock
npm ci
npm run build
.venv/bin/uvicorn app:app --host 127.0.0.1 --port 8765
```

Abrir http://127.0.0.1:8765. No exponer el servidor a una red publica.
Si el puerto esta ocupado, elegir otro con `--port` y abrir ese mismo puerto.
`requirements.lock` fija todas las versiones del entorno verificado;
`requirements.txt` enumera las dependencias directas.

## Implementado

- FastAPI, flujo determinista LangGraph y frontend local sin servicios externos.
- Catalogo configurable y validado; tres candidatos sinteticos por defecto.
- Cuatro perfiles WSM; procedencia, muestras y valores desconocidos explicitos.
- Privacidad, coste estimado y calidad de referencia como filtros previos.
- Abstencion si no quedan candidatos. Desempate por coste y luego identificador.
- Normalizacion min-max sobre los valores conocidos del catalogo completo por tarea.
- Comparacion, traza, historial SQLite y exportacion JSON.
- Estados separados para seleccion, abstencion, ejecucion completada, bloqueada y fallida.
- Adaptador Ollama para ejecucion local, sin descargas automaticas.
- Token de sesion para escrituras, validacion del Host y contenido no persistido.

## Datos de demostracion

Todos los valores de calidad, coste y emisiones son inventados para probar
el flujo. No pertenecen a modelos comerciales o abiertos reales. Las etiquetas
local-small, local-large y remote describen roles, no resultados medidos.
Las tasas sinteticas de coste incluyen un coste local no nulo; no representan
una tarifa verificada. Se multiplican por (entrada estimada + limite de salida)/1000.
La entrada se aproxima a un token por cuatro caracteres: no es tokenizacion real.
El filtro de presupuesto compara estimaciones, no garantiza gasto efectivo.
Los limites de normalizacion se conservan aunque se excluyan candidatos.

El modo predeterminado conserva la tarea declarada. El modo agéntico opcional
usa un modelo local con herramientas de consulta y aclaración. Ambos aplican
reglas locales para señales sensibles. No es un clasificador entrenado, DLP ni garantia juridica.
Los datos internos/sensibles siempre excluyen remotos. La configuracion entregada no envia solicitudes a proveedores remotos, incluso
si su candidato resulta ganador: conexion desactivada y presupuesto API 0 EUR.

## Vinculacion local opcional

En el equipo del piloto, con Ollama activo y los modelos ya instalados:

```sh
.venv/bin/python run_local.py
```

Este arranque vincula `local-small` a `llama3.2:latest` (3B) y `local-large`
a `qwen2.5:latest` (7B), sin descargar nada. Las variables de entorno explicitas
tienen prioridad. Detener antes cualquier servidor que ocupe el puerto 8765.
El contexto de ejecucion es de 4096 tokens; el modelo permanece cargado hasta
dos minutos tras la respuesta. El historial conserva su digest para identificar
la version efectiva, ya que la etiqueta `latest` puede cambiar.

Con Ollama activo y modelos ya instalados, establecer nombres exactos antes de
arrancar el servidor:

```sh
TFM_LOCAL_SMALL='nombre-local-compacto' TFM_LOCAL_LARGE='nombre-local-avanzado' .venv/bin/uvicorn app:app --host 127.0.0.1 --port 8765
```

El boton de ejecucion requiere confirmacion. El servidor recalcula la decision
y verifica que el destino existe localmente. Bloquea los metadatos remote_host,
remote_model y los nombres cloud; no reintenta con proveedores externos.
La vinculacion NO convierte las metricas sinteticas en mediciones del modelo.
Se registran latencia y tokens si Ollama los devuelve; no energia.
Las pruebas automatizadas del adaptador utilizan respuestas simuladas. Las
comprobaciones locales reales se registran aparte y no calibran la calidad.

## Privacidad y trazabilidad

No se persisten prompts ni respuestas. SQLite conserva metadatos: fecha, tarea,
politica de privacidad, presencia de senales sensibles, estimacion de longitud,
pesos, restricciones, candidatos y decision. Se pueden borrar desde Decisiones.
No hay telemetria de LangSmith activada. No se utilizan fuentes, imagenes o APIs
externas desde la interfaz. Los datos estan en data/decisions.sqlite.
No utilizar datos personales reales durante esta fase de desarrollo.

## Pruebas

Compilar primero la interfaz con `npm ci` y `npm run build` en una copia nueva.

```sh
.venv/bin/python -m unittest -v
```

## Primera tanda nueva de calibracion (P1)

El [material de calibracion](evaluation/calibration/README.md) incorpora 25 casos
publicos ficticios nuevos, cinco por familia, su rubrica y la separacion propuesta
respecto del piloto y de P2/P3. El preparador genera 25 solicitudes sin soluciones,
75 asignaciones y dos fichas de 75 filas inicialmente vacias, sin usar red ni API.
Cinco casos por familia son exploratorios: no completan el objetivo de P1 ni
habilitan puntuaciones definitivas. La primera captura parcial ya conserva 69 de 75 respuestas; faltan seis de Groq
por cuota diaria. La revisión humana sigue pendiente. Se ejecutaron 93 fixtures de código
en Docker aislado, con 84 superados; no equivalen a una puntuación global de calidad.

```sh
.venv/bin/python evaluation/calibration/prepare.py
.venv/bin/python -m unittest discover -s evaluation/calibration -p 'test_*.py' -v
```

## Trabajo en equipo

Clonar el repositorio y seguir los pasos de inicio. Trabajar en una rama por
cambio y revisar mediante pull request antes de integrar en `main`. No incluir
credenciales, datos personales, bases de datos locales ni resultados sinteticos
como si fueran mediciones. La licencia MIT original del repositorio se conserva.

## Pendiente para el TFM

El [piloto de veinte casos](evaluation/pilot/README.md) incluye enunciados,
criterios esperados, pruebas de referencia de codigo, rubrica de doble
evaluacion y ficha de valoracion. Su ejecutor captura 40 respuestas locales y
prepara paquetes anonimizados; las puntuaciones requieren revision humana.

El [plan de implementacion](IMPLEMENTATION_PLAN.md) detalla siete hitos y sus
criterios de cierre. El presupuesto remoto actual es **0 EUR**; los proveedores
remotos y SUS quedan fuera del nucleo. La recuperacion programada no acredita
por si sola autonomia multiagente. La caracterizacion empirica, medicion de
recursos y evaluacion final siguen pendientes.

## Groq Free seleccionado

La [guia de Groq](GROQ_FREE.md) describe el arranque con `run_groq.py` y la
configuracion segura mediante `groq_setup.py`. GPT-OSS 120B ya completo una prueba
real de conexion en una cuenta Free. Hay limite persistente de intentos, presupuesto
API 0 EUR y una unica ruta permitida. La calidad de Groq sigue sin caracterizar.
Cada integrante necesita su propia configuracion y clave local; no se publica.

## Conexion externa preparada

El [modulo externo y guia de adopcion](EXTERNAL_PROVIDERS.md) permite configurar
APIs compatibles con Chat Completions sin cambiar el selector. Incluye contratos
de adaptacion, autenticacion fuera del codigo, informe sin red, reserva
presupuestaria persistente y pruebas HTTP simuladas. La configuracion generica sigue desactivada. El preset separado de Groq permite
cuota gratuita con plan Free confirmado y credenciales locales; ver guia anterior.

## Catalogo y ejecucion 0.2

El catalogo por defecto es `config/catalogue.demo.json`, con datos sinteticos.
Para comprobar la carga empirica sin inventar mediciones:

```sh
TFM_CATALOG_PATH=config/catalogue.empirical.template.json .venv/bin/python run_local.py
```

La plantilla mantiene los valores desconocidos como `null` y debe abstenerse.
Para introducir valores empiricos exige fuente y, para calidad, numero de
muestras por familia. Una fuente declarada sigue necesitando revision cientifica.
El hash del catalogo queda en cada decision. Solo se desactiva un criterio de
forma explicita en la configuracion, nunca para rescatar una solicitud particular.

Se valida el fin de generacion y la salida no vacia; el formato JSON requiere un
objeto valido. Maximo dos modelos locales admisibles y un reintento por modelo
ante ciertos errores HTTP transitorios. Una salida terminada pero invalida permite
probar la alternativa. Un timeout o error de transporte detiene la solicitud:
cancelar la espera HTTP no demuestra que la GPU haya detenido la inferencia.
Limites: 90 segundos por intento y 180 segundos totales. La traza registra
intentos y tiempos sin guardar el contenido. Energia y emisiones reales son `null`.

Con Ollama y el prototipo activos, repetir la comprobacion de integracion local
(solo dos solicitudes ficticias; no calibra calidad):

```sh
.venv/bin/python evaluation/verify_local.py
```

El registro con versiones, digests y hashes del codigo queda en `data/verification-v02/`.
El gasto de API es cero; se consumen recursos locales.

Comprobacion adicional de los paquetes de evaluacion:

```sh
.venv/bin/python -m unittest discover -s evaluation/pilot -p 'test_*.py' -v
```

## Fuentes tecnicas

- FastAPI: https://fastapi.tiangolo.com/tutorial/first-steps/
- LangGraph: https://docs.langchain.com/oss/python/langgraph/graph-api
- Ollama: https://docs.ollama.com/api/generate

Estas fuentes documentan las integraciones, no respaldan los valores sinteticos.

## Agente local y cierre al 7 de diciembre

En Tipo de tarea se puede elegir «Detectar con agente local». El Qwen instalado
debe admitir herramientas; no se descarga ningún modelo automáticamente.
El modelo decide qué consultas realizar y puede pedir una aclaración.
Solo dispone de herramientas permitidas y no puede modificar privacidad,
presupuesto, pesos ni ejecutar proveedores. Los fallos detienen la selección.
Hay límites de cinco turnos, ocho llamadas y 120 segundos de análisis.
La certeza cualitativa del modelo no es una probabilidad calibrada.
El tiempo del agente se añade al del selector y a la posterior generación.

La [matriz de 43 compromisos](DELIVERY_MATRIX.md) conserva los requisitos de la
memoria y el calendario de cierre. El catálogo predeterminado continúa siendo
de demostración; el agente no lo convierte en evidencia empírica.

Comprobaciones reproducibles, desde la raíz del repositorio:

```sh
.venv/bin/python -m unittest -q
.venv/bin/python -m unittest discover -s evaluation/calibration -q
.venv/bin/python -m unittest discover -s evaluation/pilot -q
.venv/bin/python evaluation/privacy/evaluate.py --output data/verification-agent/privacy-development.json
.venv/bin/python evaluation/benchmark_overhead.py --pairs 1000
# Requiere Ollama y los dos modelos locales instalados; consume recursos locales.
.venv/bin/python evaluation/verify_agent.py --execute
```

La última comprobación hace inferencia real; las pruebas unitarias usan
transportes simulados. Sus casos son de desarrollo, no P3. El control de destinos
de ese proceso Python no inspecciona el tráfico propio de Ollama ni de todo el equipo.
Los informes locales quedan en `data/`, excluidos de Git.

Las comprobaciones de GitHub Actions usan un ejecutor estándar en este repositorio
público, sin secretos ni inferencias reales. La configuración se encuentra en
`.github/workflows/tests.yml`. Su resultado debe comprobarse después de publicar;
la existencia del archivo no acredita una ejecución superada.

## Contabilidad posterior a la generación local

La [guía de energía y costes](evaluation/energy/README.md) describe la lectura
de supuestos privados, la separación entre electricidad y amortización y la
comprobación del sensor en el Mac. La traza incorpora `execution.local_cost`.
Sin energía medida o supuestos completos conserva `null`; los precios reales
no sustituyen las métricas sintéticas del catálogo.

## Auditoría del avance de calidad y memoria

`evaluation/calibration/status.py` contrasta entradas congeladas, referencias JSON,
fuentes de código contra sus comprobaciones históricas y estado de las fichas.
No ejecuta modelos ni código generado, ni convierte propuestas IA en revisiones
humanas. El corte público está en `evaluation/evidence/quality-progress.json`.
La ficha de la memoria v3 está en `evaluation/evidence/thesis-v3.json`; el Word
y los documentos privados de respaldo se conservan fuera del repositorio.

### Contrato JSON opcional y verificación experimental (28/11/2026)

La API acepta `output_contract` cuando `expected_format` es `json`. Ejemplo de fragmento de solicitud:

```json
{
  "expected_format": "json",
  "output_contract": {
    "fields": {"resultado": "number", "estado": "string"},
    "enums": {"estado": ["listo", "pendiente"]}
  }
}
```

Tipos disponibles: `integer`, `number`, `string`, `boolean` y `string_list`; entre 1 y 16 claves de hasta 40 caracteres, con nombres ASCII en minúsculas. Ollama recibe el esquema para restringir la generación. Los adaptadores remotos mantienen su modo JSON y comprueban el contrato al recibir la respuesta. Una salida que no cumple el contrato se rechaza: la política local conserva su recuperación acotada y las restricciones del selector; la remota mantiene un único intento. La traza guarda presencia, cantidad de campos y alcance estructural, sin nombres ni enumeraciones del contrato. No se han añadido controles nuevos a la interfaz.

La validación acredita estructura, tipos, enumeraciones y límites técnicos; no acredita verdad del contenido ni calidad semántica. Omitir el contrato mantiene el modo anterior. La integración local completa se comprobó con una solicitud de literal JSON, separada de la evaluación de calidad.

`verification.py` incluye calculadora acotada sin `eval`/`exec` y comprobación estática de funciones Python; esta última no ejecuta código ni comprueba su funcionamiento. `answer_agent.py` y `field_answer_agent.py` son agentes locales experimentales, fuera del flujo ordinario de la aplicación. El segundo calcula directamente los campos a partir de expresiones propuestas por el modelo. Ambos pueden fallar por interpretación o elección de fórmulas, aunque la operación calculada sea correcta.

Se conservaron 32 condiciones y 64 llamadas locales de desarrollo, incluidos los fallos, más una generación de integración API. La respuesta directa y la generación con esquema obtuvieron 0/8 referencias completas correctas en estas variantes; el primer agente 1/8 y el seguimiento adaptativo 0/8. El esquema mejoró el cumplimiento estructural de 6/8 a 8/8. Esto no demuestra una mejora general de calidad. Los agentes no se activaron en el flujo ordinario. Evidencia resumida: `evaluation/evidence/verification-tools-development.json`.

Pasaron 152 pruebas locales: 117 del núcleo, 22 de calibración, 9 de piloto y 4 del instrumental de desarrollo. Las respuestas y llamadas detalladas de los casos sintéticos permanecen en `data/improvement`, excluido de Git. No se enviaron llamadas remotas ni se modificaron fichas humanas o métricas de calidad del catálogo.

### Auditoría local del 28/11/2026

Se contrastaron los pesos completos, manifiestos, plantillas y sistemas de ambos modelos con el registro oficial, sin descargar ni cambiar modelos. Las huellas coinciden. El servicio observado es Ollama 0.30.10; el equipo dispone de 16 GiB y el contexto solicitado de 4.096 aparece en la telemetría del runner. En ocho parejas de controles JSON, generate y chat devolvieron los mismos textos y tokens de entrada. Las pruebas básicas funcionan y persisten errores de media ponderada: una instalación íntegra y JSON válido no acreditan calidad semántica.

El manifiesto histórico de P1 no guardó la versión del servicio; se mantiene como desconocida para aquella captura. La auditoría actual y sus 24 controles quedan separados de P1 y de la prueba final. Herramientas reutilizables y protocolo: `evaluation/audit/README.md`. Evidencia resumida: `evaluation/evidence/ollama-audit.json`. Las respuestas completas permanecen en `data/audit`, excluido de Git. No se hicieron cambios de configuración ni inferencias remotas.

### Comparación de cinco candidatos locales

Se completaron 50 respuestas y cinco calentamientos con Llama 3.2, Qwen 2.5, Gemma 3, Llama 3.1 y Mistral, sin descargas de modelos ni cambios de configuración. Gemma obtuvo la mayor media Q propuesta por IA (0,753) y Llama 3.2 la menor mediana de solicitud (1,30 s); son resultados exploratorios de diez casos, no porcentajes de acierto ni validación humana. Ninguno resolvió por completo los dos casos de razonamiento y las funciones generadas superaron 43/60 pruebas. Se propone ampliar la caracterización de Gemma, con disponibilidad de versión pendiente, y conservar Llama 3.2 como referencia compacta. Los bindings y el catálogo siguen sin cambios.

Protocolo: `evaluation/selection/README.md`; fichas: `evaluation/selection/model-cards.json`; resumen: `evaluation/evidence/local-model-comparison.json`. Se verifican versión de servicio y digests durante cada ejecución. Las 156 pruebas locales del software pasaron (117 núcleo, 22 calibración, 9 piloto, 4 instrumental y 4 selección); no equivalen a las pruebas de corrección del código generado. La evaluación no mide energía ni coste eléctrico y no usa inferencias remotas.

### Materiales de P1 ampliados el 30/11/2026

[Paquete de caracterización](evaluation/experiment/README.md): cien casos, veinte por familia, con referencias, rúbrica y fixtures; veinticinco conservan exposición exploratoria y setenta y cinco son nuevos. Exportación local separa solicitudes y soluciones, mantiene las hojas de revisión vacías y rechaza P2/P3. Cinco comprobaciones nuevas superadas, incluidas referencias de los noventa fixtures nuevos. No se ejecutaron modelos ni se modificaron fichas previas. P2/P3, revisión semántica, configuración y congelación siguen pendientes; no es todavía el experimento formal.

### Particiones P2/P3 preparadas el 30/11/2026

[Custodia y procedimiento](evaluation/experiment/PARTITIONS.md): 25 solicitudes P2 y 75 P3 redactadas, con referencias y diez identificadores P3-op fijados antes de resultados. Los materiales completos quedan locales fuera de Git; solo se publica [el compromiso de integridad](evaluation/evidence/partitions-commitment.json). Se corrigieron tres tareas próximas a desarrollo y una referencia de código antes de inferir. Las 120 referencias de código superaron comprobación separada. Diez pruebas del instrumental de materiales pasaron; no son resultados de modelos. Se actualiza así la preparación pendiente descrita en las notas históricas: faltan revisión semántica/humana y configuración congelada. La copia por hashes no es todavía el protocolo definitivo ni prueba de independencia.

### Configuración técnica P1 del 30/11/2026

[Configuración y límites](evaluation/experiment/CONFIGURATION.md): se conservan Llama 3.2 y Qwen 2.5 con digests comprobados y Ollama 0.30.10. Se fijan contexto 4096, salida máxima 512, temperatura 0, semilla 42 y política de un intento de caracterización de 120 s, independiente de la recuperación de la aplicación. Hay 200 asignaciones P1 preparadas sin soluciones en los payloads; no son inferencias realizadas. La inspección solo consulta metadatos locales y detecta cambios de versión, digest, plantilla o destino remoto. Pasan 17 comprobaciones del instrumental de materiales, siete nuevas. No hay opción de ejecución en esta herramienta. Revisiones reales, cierre del protocolo y capturador formal pendientes. Evidencia: `evaluation/evidence/p1-configuration-preparation.json`.
