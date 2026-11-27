# Protocolo inicial de caracterizacion: P1, tanda de 25

Estado: borrador exploratorio, 27/11/2026. No se ha ejecutado este lote.
Material sintetico con asistencia de IA; revision humana y fecha de congelacion
pendientes. Los 20 casos del piloto previo quedan excluidos de P1, P2 y P3.

## Alcance y particiones

| Particion | Uso | Tamano previsto | Estado |
| --- | --- | ---: | --- |
| Piloto previo | Viabilidad; nunca prueba final ni caracterizacion nueva | 20 | Material y ejecuciones previas independientes |
| P1 | Estimar calidad por modelo/familia | 100, veinte por familia | Preparados los primeros 25; faltan 75 |
| P2 | Diagnosticar y ajustar decisiones | 25 | Reservada; sin enunciados preparados ni ejecuciones |
| P3 | Prueba final con decisiones congeladas | 75 | Reservada; sin enunciados preparados ni ejecuciones |

Los 25 casos nuevos son un subconjunto propuesto de P1, no otros 25 adicionales
al objetivo de cien. No se generan niveles de dificultad a partir de longitud.
Cada caso tiene grupo semantico propio; variar numeros o nombres no crea un grupo
nuevo independiente. El validador evita duplicados exactos, no acredita independencia
semantica. Los integrantes deben revisar temas, soluciones y grupos antes de congelar.

Antes de evaluar formalmente el selector, completar P1 y construir P2/P3 con grupos
independientes. Preparar y sellar los materiales finales antes de mirar resultados
que pudieran inducir a seleccionarlos a conveniencia. Mantener P3 fuera de los
comandos de calibracion y no cambiar el router tras abrirlo. Esta entrega no afirma
que exista ya un conjunto final sellado: quedan reservados su uso e identificadores.
El alcance completo requiere acuerdo con el director; Groq es una extension del
nucleo local y no cambia automaticamente las 430 inferencias propuestas previamente.

## Modelos y diseno de captura

Misma solicitud en Llama 3.2 local, Qwen 2.5 local y GPT-OSS 120B en Groq Free:
25 x 3 = 75 respuestas previstas. Dar al modelo solo el enunciado, sin soluciones,
criterios, nombre de familia, notas humanas ni respuestas de otro modelo.

- Un intento inicial por caso/modelo, no reintentos selectivos de respuestas malas.
- Objetivo de salida de 512 tokens en los tres modelos. No confundir mismo limite
  con igual computo: tokenizadores y razonamiento interno pueden ser distintos.
- Locales: contexto 4096, temperatura 0, semilla 42; verificar digest real al iniciar
  y cerrar cada bloque y que Ollama no respalda el modelo en cloud. No descargar.
- Groq: mismo modelo fijo, esfuerzo de razonamiento bajo, razonamiento no incluido,
  parametros del preset revisado. No enviar soluciones en prompts de sistema.
- Todas las solicitudes de esta tanda son publicas y sinteticas, con autorizacion
  remota explicita. La evaluacion de privacidad requiere un conjunto separado.
- Registrar orden real, carga, tiempos, tokens reportados, finalizacion, errores,
  parametros, fecha, commit y hashes. El plan propuesto rota el primer modelo;
  no acredita contrabalanceo ejecutado ni controla por si solo efectos termicos.
- No comparar latencias sin considerar carga y longitud; Groq y locales usan
  hardware y servicios diferentes. No atribuir la diferencia solo al modelo.
- La cuota local de Groq es 20 intentos/dia, 100 acumulados y 30 s de intervalo.
  25 casos requieren como minimo dos dias UTC si no hay otros intentos, mas si
  quedan menos disponibles. Fallos tambien consumen intentos. Las cuotas reales
  del proveedor pueden ser mas restrictivas o compartirse con otros usos.
- Sin gasto de API: cuenta en Free, ruta permitida y ninguna alternativa de pago.
  La confirmacion de cuenta debe seguir vigente; el programa no acredita el plan
  automaticamente. No aumentar presupuesto ni borrar contadores para acabar el lote.

La preparacion de este paquete no ejecuta los modelos. `requests.jsonl` y el plan
son entradas para una captura posterior. El ejecutor del piloto anterior esta
fijado a sus veinte casos y no debe utilizarse con este lote sin adaptacion.
El siguiente incremento debe conectar estas entradas con la captura controlada,
conservando limites y sin hacer pasar la caracterizacion por WSM: se necesita
medir tambien los modelos que el selector no elegiria.

## Evaluacion y carga de resultados

Aplicar RUBRIC.md a las respuestas anonimizadas. Referencias numericas/JSON y
pruebas de codigo estan preparadas, no ejecutadas. Dos revisores humanos; fichas
vacias inicialmente. Conservar cada valoracion y cada respuesta localmente fuera
de Git. No publicar tiempos o identificadores de modelo en sus cuadernos.

Con cinco casos por familia solo se informaran resultados exploratorios, numero
observado, dispersion y fallos. No cargar medias de esta tanda como catalogo
definitivo ni prometer intervalos fiables. El objetivo sigue en veinte casos por
familia/modelo; antes de usar esos perfiles hay que documentar sus limites.

No sustituir coste local por cero. El precio de Groq es cero condicionado a su
cuota Free; no representa el coste energetico ni el precio comercial del modelo.
Energia y emisiones no medidas siguen null. La calidad no completa los datos de
coste local necesarios para habilitar un catalogo empirico operativo.

## Implementacion de captura exploratoria

El ejecutor reanudable `capture.py` ya conecta este material con los dos modelos
locales y Groq Free, sin WSM. Por defecto no genera; `--execute` activa la captura.
Guarda intenciones y respuestas, conserva truncamientos disponibles y respeta la
cuota compartida. La agenda ejecutada se declara por bloques locales con una
secuencia remota concurrente, no como el contrabalanceo propuesto inicialmente.
La captura actual sigue siendo exploratoria: la revision humana de rubrica y la
preparacion de P2/P3 pendientes impiden presentarla como evaluacion final cerrada.
