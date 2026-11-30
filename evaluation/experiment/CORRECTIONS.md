# Correcciones y diagnóstico posterior a P1

Revisión del 30/11/2026. Las 200 respuestas P1 y sus materiales congelados se conservan. `METHOD.md` y su registro técnico corresponden al diseño fijado antes de esa captura; sus frases sobre implementaciones pendientes describen aquel corte. Este documento registra la implementación posterior y no modifica retrospectivamente esos hashes.

## Código comprobado en aislamiento

`code_checks.py` ejecuta las cuarenta respuestas originales en Docker Linux/arm64, con imagen local fijada por digest, sin descargar imágenes, sin red, usuario sin privilegios, raíz y carpeta de trabajo de solo lectura, capacidades retiradas y límites de CPU, memoria, procesos y tiempo. Los controles observados aceptaron una función correcta, detectaron mutación, rechazaron imports y cortaron un bucle infinito. No se ejecuta código generado en el Mac anfitrión.

Se mantienen 121 fixtures por generador. Llama supera 106/121 y todos los fixtures en 16/20 funciones; Qwen, 120/121 y 19/20. El cero conservado en diccionarios, el tipo lista frente a tupla, el vacío y la intersección de intervalos explican desacuerdos observados. No se corrigen las respuestas antes de evaluarlas. Extraer un bloque Markdown único permite probarlo, pero se conserva el incumplimiento del formato pedido. Pasar fixtures no prueba todo el contrato ni produce Q_IA automáticamente.

## Contratos y razonamiento

Se detectaron tipos insuficientemente explícitos en P1-R09 y P1-R17, y conviene precisar la escala decimal de probabilidades en P1-R13. Son aclaraciones para nuevas variantes: no se cambian los enunciados ni los resultados originales. Los contratos de diagnóstico se construyen con nombres y tipos, sin valores de respuesta, enums de soluciones ni referencias enviadas al generador. La API de Ollama permite JSON y esquemas; eso restringe estructura, no demuestra la corrección del contenido ([documentación oficial](https://docs.ollama.com/capabilities/structured-outputs)).

| Diagnóstico | Generaciones | Coincidencias completas en controles | Decisión |
| --- | ---: | --- | --- |
| JSON directo / tipos / comprobación breve | 52 locales | 0/12, 0/12 y 3/12 | Ninguna política supera el criterio fijado |
| Plan aritmético ejecutado por calculadora | 22 locales | 5/10 en controles reutilizados; 4/12 en nuevos, 0/6 Llama y 4/6 Qwen | No supera el criterio fijado |
| GPT-OSS 120B en Groq Free | 6 remotas | 6/6 en los mismos seis controles nuevos | Candidato a caracterizar; no perfil empírico ni prueba independiente |

Las 52 llamadas incluyen cuatro fallos conocidos de P1 como desarrollo; los controles tienen mecanismos relacionados y no se presentan como independientes. Las 22 siguientes se planificaron después del primer diagnóstico: cinco controles reutilizados y seis nuevos, dos generadores. La calculadora ejecuta expresiones exactas y construye los campos numéricos sin que el modelo pueda sobrescribirlos; no comprueba que la expresión corresponda semánticamente al problema. Se conservan los intentos fallidos, sin repetirlos selectivamente. Estos 80 intentos de desarrollo (74 locales y seis remotos) están fuera de las 430 inferencias del núcleo.

El contraste remoto reutiliza seis ejercicios numéricos sintéticos ya examinados, con presupuesto autorizado cero, configuración Free, confirmación vigente y contador compartido: veinte intentos diarios, cien acumulados y al menos treinta segundos entre ellos. No se renovó la confirmación ni se ampliaron cuotas. El nombre del modelo y su funcionamiento son los del proveedor; no hay digest de pesos remoto verificable ([modelo](https://console.groq.com/docs/model/openai/gpt-oss-120b), [límites](https://console.groq.com/docs/rate-limits)). No se compara causalmente velocidad ni presupuesto de razonamiento con Ollama.

## Aplicación al cierre del trabajo

Las variantes locales permanecen como diagnósticos; no se activan en la aplicación ni se presentan como mejoras fiables. El catálogo continúa sintético. La extensión propuesta limitaría Groq a razonamiento público: veinte solicitudes P1, cinco P2 y quince P3 adicionales, cuarenta inferencias. Si se adopta, el total sería 470, previa documentación y congelación del protocolo; aquellas llamadas Groq no se realizaron. La ampliación posterior utiliza Mistral: veinte P1 capturadas; P2/P3 permanecen pendientes, según MISTRAL.md. Los datos internos o sensibles conservan su restricción local. Si ningún destino admisible alcanza calidad suficiente, procede abstención.

La inspección asistida de los cuarenta contratos de código se ha realizado y conserva seis incumplimientos y una duda. Faltan consolidación de Q_IA, catálogo empírico, normalización P2, comparación P3, privacidad independiente y costes/energía defendibles. Los controles del juez y los diagnósticos no se convierten en revisiones de Maite o Arturo ni en aprobación académica.

## Caracterización Mistral posterior

Caracterización Mistral P1 completada: veinte solicitudes públicas originales de razonamiento, veinte respuestas sin truncar y 19/20 coincidencias JSON tipadas. En esas mismas solicitudes locales originales: Llama 1/20 y Qwen 1/20. La única discrepancia Mistral es la representación de una hora, numérica frente a la cadena de referencia; el contrato original era ambiguo. La observación posterior no cambia el 19/20. Salida remota máxima 4096, incluido razonamiento, frente a 512 locales; contraste descriptivo, sin afirmar superioridad a igual cómputo ni calidad general. La referencia y el denominador no se modifican para resolver la discrepancia de representación.
