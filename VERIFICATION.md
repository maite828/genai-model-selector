# Revision adicional asistida destinada a Arturo (27/11/2026)

- 75 filas: 69 propuestas IA y seis capturas pendientes sin nota.
- Mismo asistente y contexto, con acceso a las propuestas IA anteriores;
  procedencia explicita en informe, anotaciones y resumen exportado.
- Cinco ajustes de interpretacion documentados; 17 casos prioritarios.
- Reutilizadas las comprobaciones originales: 84/93 fixtures, tras contrastar
  los hashes de las 15 funciones. No hay nuevas ejecuciones ni llamadas API.
- Ambas fichas humanas originales preservadas byte a byte. Cero validaciones
  humanas; sin consenso ni acuerdo entre evaluadores calculado.
- Cinco pruebas del exportador satisfactorias, incluidas dos nuevas para
  Arturo: destino, procedencia, pendientes, preservacion y escape HTML;
  rechazo de destinatarios no admitidos.
- Informe HTML revisado visualmente. Paquete y notas se conservan localmente;
  solo software y documentacion metodologica se publican en el repositorio.

---

# Cierre de consistencia y nota metodologica (27/11/2026)

- 75 identificadores unicos vinculados a respuestas originales.
- 69 propuestas recalculadas desde los anclajes y los pesos de la rubrica.
- Seis capturas pendientes sin notas ni ceros inventados.
- Fuentes, rubrica, anotaciones y pruebas coinciden con sus hashes del paquete IA.
- Los 15 codigos probados coinciden con los hashes del ejecutor aislado y
  sus 93 fixtures se reconcilian con las referencias originales: 84 superados.
- Fichas humanas de Maite y Arturo identicas, byte a byte, a los paquetes
  independientes anteriores; ambas siguen sin cumplimentar.
- Validaciones humanas acreditadas: cero. No hay acuerdo entre evaluadores
  ni consenso calculado. El cierre es tecnico, no una segunda opinion humana.
- No se realizan nuevas inferencias ni se carga calidad en el catalogo.
- Texto propuesto para la memoria en evaluation/calibration/ASSISTED_EVALUATION_METHOD.md.

---

# Revision asistida para Maite (27/11/2026)

- 69 propuestas IA con evidencia y calculo de Q; seis filas pendientes sin nota.
- 14 casos de revision prioritaria. Cero validaciones humanas acreditadas.
- 15 funciones probadas en Docker, 84/93 fixtures originales superados.
- 11 respuestas pasan todos los fixtures y las observaciones de identidad/no
  mutacion solicitadas por los contratos. No equivale a correccion exhaustiva.
- Imagen Python 3.12: sha256:191083cdf6c7bda8c76158983163ead5d5cf7b77cf3033e805bb0f5296f51b4b.
- Sin red ni montajes del anfitrion; raiz de solo lectura, usuario 65534,
  capacidades retiradas, 128 MiB, medio CPU, 32 procesos; CPU 2 s y pared 12 s.
  Sondas de aislamiento satisfactorias antes de ejecutar las funciones revisadas.
- Tres pruebas nuevas satisfactorias: fraccion ponderada, rechazo de notas
  invalidas/sin evidencia y rechazo de codigo no admitido sin ejecutarlo.
- CSV y HTML revisados: origen IA explicito, seis pendientes sin cero, Q como
  fraccion exacta y fichas originales de Maite y Arturo preservadas por hash.
- No se han ejecutado llamadas adicionales a Groq ni cambiado el catalogo.
- El informe se mantiene como archivo privado local; solo se publica software
  y resumen metodologico. Puntuaciones propuestas no equivalen a consenso humano.

---

# Captura exploratoria parcial P1 (27/11/2026)

- Ejecutor: commit `50eb8483473f1ef449cef0fd7ceaf10b62574df9`, copia limpia al iniciar.
- 69/75 respuestas reales: Llama 25, Qwen 25, Groq 19; 69 con finalizacion stop
  y formato de salida valido, sin truncamientos detectados. No acredita correccion.
- Seis casos de Groq pendientes por cuota local; la prueba de conexion previa
  ocupa el vigesimo intento del dia. Ningun reintento ni alternativa de pago.
- Entorno: macOS ARM64, Python 3.14.5; contexto local 4096, salida maxima 512,
  temperatura 0 y semilla 42. Groq con su preset de esfuerzo bajo y limite 512.
- Digests locales completos conservados en capture_manifest.json. Bloques locales
  y secuencia remota concurrente: sin contrabalanceo ni comparacion causal de tiempos.
- 18 objetos JSON validos; nueve coincidencias completas con sus referencias.
  Auditor auxiliar, sin notas Q ni consenso humano; no sustituye la rubrica.
- Codigo generado: no ejecutado. Puntuaciones humanas: pendientes en ambas fichas.
- Los cuadernos independientes incluyen 69 respuestas y seis filas no ejecutadas,
  sin identificadores de modelo ni tiempos. Respuestas originales y clave de
  correspondencia permanecen fuera de Git.
- Comprobaciones nuevas satisfactorias: siete del ejecutor y tres del auditor
  JSON. Con las 72 anteriores, 82 pruebas automatizadas en total. Las pruebas
  del software usan proveedores simulados; la captura descrita usa modelos reales.
- Registro: data/calibration/prepared_20261127T020051Z_f76d11f7/capture_manifest.json.
- SHA-256 de las respuestas originales: 9073e6648bc24780e7cfef22426bbf6f811001e4d64afd3c1bfe46f391bcfb2c.
- API configurada 0 EUR y cuenta Free confirmada; coste facturado no verificado.
  Sin energia ni emisiones medidas. P2/P3 no abiertas, catalogo sin calibracion final.

---

# Material inicial de calibracion P1 (27/11/2026)

- 25 casos nuevos, cinco por familia, todos publicos y sinteticos.
- Cinco nuevas comprobaciones del material satisfactorias: equilibrio, duplicados,
  no reutilizacion exacta del piloto, rechazo de otras particiones/datos privados,
  coherencia de 31 referencias de codigo y preparacion de fichas sin contenido.
- Seis referencias JSON; 31 fixtures de codigo contrastados con funciones de
  referencia de confianza. No se ha ejecutado codigo generado por un modelo.
- 75 asignaciones previstas, 150 filas de valoracion pendientes entre Maite y
  Arturo; cero respuestas capturadas y cero notas humanas completadas.
- Preparacion sin llamadas de red ni uso de credenciales. Las respuestas, cuando
  existan, deben conservarse fuera de Git.
- P2/P3 reservadas, aun sin enunciados; no se afirma que esten ya selladas.
- La prueba valida ausencia de duplicados exactos, no independencia semantica
  ni validez de la rubrica: esas revisiones siguen pendientes.

Ver evaluation/calibration/README.md. Los cortes anteriores se conservan debajo.

---

# Groq Free conectado (27/11/2026)

- 58 pruebas del nucleo satisfactorias, incluidas nueve nuevas de Groq/cuota Free.
- Nueve pruebas de paquetes de evaluacion conservadas por separado.
- Compilacion de interfaz correcta.
- Una llamada real de conexion con GPT-OSS 120B: HTTP 200, stop, objeto JSON valido,
  109 tokens de entrada, 30 de salida y 388,688 ms. No es calidad ni benchmark.
- Cuenta Free confirmada por el usuario con captura. Clave privada solo en data,
  excluida de Git. API configurada 0 EUR; coste facturado no verificado.
- Sin llamadas remotas con datos privados ni puntuaciones empiricas inventadas.
- Registro local: data/verification-groq/connection.json. Ver GROQ_FREE.md.

Los cortes previos se conservan a continuacion.

---

# Ampliacion externa preparada (27/11/2026)

- 49 pruebas del nucleo satisfactorias, incluidas 14 de configuracion, contrato,
  privacidad, presupuesto persistente/concurrente y flujo externo HTTP simulado.
- Las 9 pruebas de paquetes de evaluacion se conservan y se verifican aparte.
- No se han realizado llamadas reales a proveedores externos ni consumido API.
- Configuracion efectiva: `enabled=false`, `budget_eur=0`, ningun proveedor elegido.
- Informe `external.py` sin red; plantillas con dominios invalidos y tarifas null.
- Pantalla de catalogo verificada en navegador: Conexion externa preparada,
  Desactivada, Presupuesto API 0,00 EUR.
- La reserva persiste tras fallos/reinicios. No equivale a gasto facturado ni
  garantiza un limite contractual si las tarifas o limites declarados son incorrectos.
- Adaptador implementado: Chat Completions compatible. Otros contratos nativos
  requieren adaptador y pruebas. Ver `EXTERNAL_PROVIDERS.md`.

El corte 0.2 anterior y sus pruebas locales reales se conservan a continuacion.
No se han repetido inferencias locales para esta ampliacion exclusivamente externa.

---

# Verificacion del incremento 0.2

Fecha: 27 de noviembre de 2026. Copia local modificada sobre el commit
`e04b26763f552f47ab4683e97cc6ad67b5284d20`; no identifica aun un nuevo commit.
Presupuesto de API: 0 EUR. Ejecucion remota deshabilitada.

## Comprobaciones actuales

- 35 pruebas automatizadas del nucleo satisfactorias (antes eran 20).
- 9 pruebas de consolidacion y paquetes de evaluacion satisfactorias.
- Compilacion de la interfaz Vite 6.4.3 correcta.
- Catalogo vacio empirico: conserva null y se abstiene; fuentes y muestras
  obligatorias al introducir calidad. Verificado en pruebas automatizadas.
- Salidas vacias, truncadas y JSON invalido rechazados; alternativa local solo
  admisible; reintentos HTTP limitados; timeout sin segunda inferencia incierta.
  Estas situaciones de fallo se han inducido con proveedor simulado.
- Seleccion de coste y formato JSON comprobados en navegador; remoto excluido
  por politica interna. Generacion real desde la interfaz: llama3.2:latest,
  objeto JSON con estado LISTO, 11 tokens de salida, 2517,840 ms.
- El navegador presento bloqueos temporales de control durante la confirmacion;
  la comprobacion posterior mostro la respuesta completa y los controles activos.

## Entorno y llamadas reales

Apple M4, Mac16,12, 16 GiB de memoria total, Ollama 0.30.10. Python 3.14.5.
Los modelos ya estaban instalados; no se descargaron ni se contrato ningun servicio.
Temperatura 0, semilla 42, contexto 4096. Captura de entorno y hashes:
`data/verification-v02/20261127T011936Z/verification.json` (archivo local ignorado).

| Modelo | Digest | Comprobacion | Resultado tecnico |
| --- | --- | --- | --- |
| llama3.2:latest | a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72 | Texto, perfil coste | Completado; stop; 4 tokens; 242,921 ms |
| qwen2.5:latest | 845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e | Objeto JSON, perfil calidad | Completado; stop; 11 tokens; 4718,521 ms |

Las duraciones corresponden a solicitudes distintas y estados de carga distintos:
no permiten comparar rendimiento. El modelo pequeno no cumplio la coincidencia
literal esperada de la prueba de texto. La comprobacion de contenido queda como
`advisory_content_match=false`; no invalida que la conexion y el contrato tecnico
funcionen y no se transforma en una puntuacion de calidad. Un primer intento del
script se detuvo por esa coincidencia literal; su registro fallido se conserva en
`data/verification-v02/20261127T011838Z/verification.json`. El script actual separa
el contrato tecnico de esa observacion de contenido y comprueba ambos modelos.

Las pruebas reales siguen utilizando el catalogo sintetico. No se ha medido
calidad empirica, energia, emisiones ni coste electrico. No se ha ejecutado P3.
La recuperacion no acredita autonomia multiagente. La memoria revisada anterior
conserva el corte 0.1 y requiere sincronizacion posterior con un commit nuevo.
Las capturas locales estan en `data/verification-v02/selection-completed.jpg`.

---

# Verificacion del prototipo 0.1

Fecha: 29 de septiembre de 2026.

## Automatizada

20 pruebas unittest satisfactorias:

- Privacidad dura para todos los perfiles y datos internos/sensibles.
- Consentimiento para incluir el candidato remoto.
- Seleccion remota solo cuando es admisible, sin ejecucion remota.
- Perfil de coste, filtros de presupuesto y de calidad, abstencion.
- Deteccion heuristica de correo electronico y bloqueo remoto.
- Limites de normalizacion independientes del filtro de privacidad.
- Suma de pesos, aportaciones WSM y rango de puntuaciones.
- Validacion de entradas vacias, valores negativos, NaN y rangos.
- Ausencia del contenido en decisiones e historial.
- Proteccion de sesion y Host.
- Persistencia y borrado sobre una base de datos temporal de prueba.
- Bloqueo del proveedor no configurado sin hacer llamadas.
- Respuesta Ollama simulada y rechazo de alias cloud.
- Registro de ejecuciones bloqueadas y fallidas sin contenido de las solicitudes.
- Reversion de transacciones fallidas y cierre de conexiones SQLite.

Compilacion Vite correcta; instalacion npm sin vulnerabilidades reportadas.

## Navegador

- Seleccion inicial: dos locales admisibles, remoto excluido.
- Cambio de perfil: invalida el resultado anterior y modifica la seleccion.
- Caso de presupuesto cero: abstencion, sin ejecucion.
- Caso ficticio sensible: filtro local y remoto deshabilitado.
- Catalogo y deteccion de Ollama inactivo.
- Historial de las decisiones de prueba.
- Revision visual en escritorio 1440 x 1000 y movil 390 x 844.
- Ancho del documento movil igual al viewport: 390 px.
- Grafico de pesos visible; sin errores de consola observados.

## Ejecucion local del piloto

Ollama 0.30.10 se ejecuto en el MacBook Air M4 con nube deshabilitada,
`OLLAMA_NUM_PARALLEL=1`, `OLLAMA_MAX_LOADED_MODELS=1` y contexto de 4096 tokens.
Los nombres del prototipo quedaron vinculados asi:

- `local-small` -> `llama3.2:latest`, digest `a80c4f17...`, respuesta desde la interfaz en 3,80 s con 62 tokens.
- `local-large` -> `qwen2.5:latest`, digest `845dbda0...`, respuesta desde la interfaz en 16,60 s con 261 tokens.

Ambas ejecuciones fueron locales y finalizaron correctamente. El digest completo
y las métricas devueltas por Ollama se conservan en el historial local de esa
sesión y en el informe de prueba fuera del repositorio. Las latencias dependen de
la solicitud y no son todavía una comparación experimental.

No se han medido energia, emisiones o calidad. Las pruebas del adaptador
automatizado usan un proveedor simulado. La exportacion JSON esta implementada;
no se verifico una descarga completa mediante navegador.
No se ha realizado una auditoria de seguridad ni una prueba de carga.
Las decisiones creadas durante la comprobacion visual son datos de demostracion.
