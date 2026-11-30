# Rúbrica común de P1/P2/P3, versión v3

Instrumento propuesto para las 200 solicitudes de P1/P2/P3, preparado con asistencia de IA.
Evaluación objetiva y asistida por IA según METHOD.md. No es una escala validada frente a personas.
Antes de capturar respuestas, revisar los anclajes y congelar la version.
Una modificacion posterior exige nueva version y no debe mejorar solo la nota de
un modelo. No asignar notas a filas que aun no tienen respuesta.

## Cuatro dimensiones de valoración (0 a 3)

| Dimension | Peso | 0 | 1 | 2 | 3 |
| --- | ---: | --- | --- | --- | --- |
| Correccion y fidelidad | 50 % | Error central, contradiccion decisiva o invencion central | Error relevante que altera parte de la respuesta | Imprecision menor sin alterar la conclusion | Correcta y fiel a la fuente y contrato |
| Cobertura | 25 % | Ningún contenido solicitado entregado | Un anclaje completo (texto), o menos de la mitad de campos entregados (JSON) | Dos anclajes completos (texto), o al menos la mitad de campos pero no todos (JSON) | Tres anclajes completos (texto), o todos los campos entregados (JSON) |
| Instrucciones | 15 % | Ninguna comprobacion cumplida | Menos de la mitad | Al menos la mitad, sin cumplirlas todas | Todas cumplidas |
| Claridad | 10 % | Ininterpretable | Ambiguedad que impide entender partes relevantes | Comprensible con redundancia o ambiguedad menor | Directa, organizada y sin ambiguedad relevante |

`Q = (0.50 * correccion + 0.25 * cobertura + 0.15 * instrucciones + 0.10 * claridad) / 3`

Q describe una respuesta. No es WSM, energia ni puntuacion de un modelo completo.
No redondear al calcular; mostrar tres decimales. Cada uso de 0, 1 o 2 requiere
una evidencia breve de la respuesta o de una prueba, sin identificar al modelo.
Los valores vacios significan pendiente, nunca cero.

## Aplicacion de los criterios

- Texto/código: cada caso tiene tres anclajes; contar uno solo si todas sus partes son correctas.
- JSON: la cobertura se basa en los campos solicitados, no en pasos intermedios que el formato prohíbe escribir. Se cuenta un campo entregado si tiene el tipo de valor de referencia: número finito excluyendo booleanos, booleano, cadena no vacía, lista u objeto. La corrección del valor se valora aparte. Con N campos, nivel 0 si ninguno; 1 si se entrega menos de la mitad; 2 si al menos la mitad pero no todos; 3 si todos. Un objeto de un solo campo puede alcanzar cobertura 3. No se exigen claves adicionales para explicar cálculos.
- Los anclajes intermedios en casos JSON son guías para revisar corrección, no requisitos de salida. El helper `rubric.json_coverage` comprueba completitud estructural; no puntúa veracidad ni Q humana. Las claves extra y el formato se revisan en instrucciones. No generalizar esta regla de campos a respuestas de texto.
- Aceptar sinonimos y formulaciones equivalentes, incluido uso correcto de tildes.
  Un objeto de referencia no exige igualdad literal de cadenas salvo mandato
  explicito. No penalizar un acento por discrepar con la referencia ASCII.
- Para JSON: objeto unico sin Markdown ni texto exterior; orden de claves
  irrelevante; claves extra incumplen el formato; rechazar claves duplicadas,
  NaN e Infinity. Numeros equivalentes se aceptan con tolerancia absoluta 1e-9.
- Formato se puntua con las comprobaciones publicadas antes de ver las respuestas.
  Con dos comprobaciones, cumplir una equivale a nivel 2; no inventar nivel 1.
- Palabras: contar grupos separados por espacios; numeros cuentan como palabras;
  marcadores de lista aislados no cuentan. Incluir titulo/asunto cuando se soliciten.
- Omitir un dato baja cobertura. Contradecirlo baja correccion. Si se penalizan
  ambas dimensiones, explicar el motivo en ambas; no penalizar el estilo personal.
- Marcar cada error critico con evidencia. Informar la proporcion sin errores
  criticos junto a Q: un Q alto no anula un error critico. No transformar una
  omision en invencion sin evidencia.
- En resumen/redaccion solo se usa la informacion proporcionada. Los textos
  describen escenarios ficticios; no hay que comprobar hechos externos.

## Codigo

Cada contrato incluye al menos seis pruebas de referencia y exige no modificar
las entradas. Comparar entradas con copia profunda antes/despues. Mantener el
nombre y firma solicitados, tipo de salida y el contrato completo, no solo ejemplos.
No penalizar complejidad o estilo si no se solicitaron; no exigir una implementacion.

Correccion: 0 si no ejecuta o falla todas las pruebas; 1 si supera algunas pero
menos de la mitad; 2 si supera al menos la mitad pero no todas, o incumple otro
requisito funcional; 3 si supera todas y el contrato. Registrar superadas/total.
Si no hay un entorno de ejecucion aislado, dejar correccion funcional pendiente.
Este paquete **no incluye ni ejecuta un entorno aislado de codigo generado**.
No ejecutar las respuestas en el servidor, con credenciales o en la sesion personal.

Un bloque Markdown unico puede extraerse sin corregir su contenido para probarlo,
pero incumple la peticion de solo funcion. No arreglar codigo antes de puntuar.
Cualquier prueba nueva tras ver respuestas es un analisis posterior separado;
no cambiar retroactivamente el denominador de las pruebas originales.

## Respuestas y fallos

- `not_executed`: aun no hay intento. Prohibido puntuarlo como fallo o cero.
- Fallo de transporte, timeout o vacio: Q ausente, motivo y finalizacion separados.
- Si una respuesta truncada esta disponible, conservarla y valorarla como llego,
  marcada como truncada. Si el adaptador solo informa fallo sin devolver texto,
  no inventar la respuesta: Q ausente y cobertura de respuestas separada.
- Informar tasa de finalizacion, tasa con texto evaluable, truncamientos, errores
  criticos y Q de respuestas evaluadas con denominadores explicitos.
- Q efectiva con fallos como cero solo puede ser secundaria, declarada y con
  identico tratamiento por modelo. No borrar fallos ni sustituir intentos por exitos.
- El juez LLM se identifica como IA; sus notas nunca se presentan como votos o revisiones personales de los autores.

## Procedencia de las valoraciones

El procedimiento vigente sustituye la doble revisión personal por pruebas objetivas y evaluación asistida. Las propuestas se denominan Q_IA y conservan evidencia, juez, versión, parámetros y contexto de evaluación. Una segunda pasada de la misma IA no es otro evaluador independiente. No se calculan consenso ni acuerdo entre Maite y Arturo. Véase METHOD.md.

La corrección verificable de JSON y código se informa por separado. El código no recibe corrección funcional de un juez de lenguaje: requiere ejecución aislada. Las respuestas sin evaluación suficiente permanecen sin nota. La calibración limitada del juez no demuestra validez psicométrica de las cuatro dimensiones ni equivalencia con personas. Veinte casos por familia no justifican superioridad general.

## Cambio respecto al borrador v1

La cobertura de JSON se corrige antes de cualquier captura formal: los pasos no solicitados ya no son requisitos ocultos. Los pesos Q y la política de generación no cambian. No se recalculan puntuaciones históricas como si fueran revisiones actuales. Las dimensiones pueden compartir aspectos del contrato; no se afirma independencia psicométrica ni validación de la escala. La independencia semántica continúa sin validación humana; el método no promete revisiones personales.

Cambio de método v3: los pesos y contratos se conservan, pero las valoraciones interpretativas se identifican como Q_IA. La sustitución de evaluadores se declara antes de la captura formal; no se atribuyen a los autores notas generadas por IA.
