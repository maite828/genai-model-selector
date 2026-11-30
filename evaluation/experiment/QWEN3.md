# Candidato local Qwen3 para razonamiento

Este desarrollo caracteriza `qwen3:8b` en los veinte casos públicos sintéticos originales `P1-R01` a `P1-R20`. Se mantienen enunciados, referencias y comprobación tipada. El candidato se eligió después de conocer las respuestas locales y Mistral: constituye desarrollo exploratorio, sin independencia de la prueba final ni adopción automática en el catálogo.

## Modelo y política

Ollama 0.30.10, Q4_K_M, 5.225.388.164 bytes descargados y digest `500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41`. El modelo se ejecuta en el Mac de 16 GiB. La captura rechaza modelos respaldados por un servicio remoto y comprueba versión, digest y hashes de plantilla, sistema y parámetros antes y después de cada llamada.

Se fija `/api/chat`, `think=true`, objeto JSON, sin streaming, contexto 8192, máximo solicitado 4096 tokens de generación, temperatura 0,6, top_p 0,95, top_k 20, min_p 0 y semilla 42. El muestreo sigue la [ficha oficial Qwen3](https://huggingface.co/Qwen/Qwen3-8B). El contexto y el límite son decisiones de este despliegue; no son los máximos recomendados por el fabricante. No se añade mensaje de sistema, solución, herramientas o aclaraciones a los enunciados originales.

Un primer control literal mediante `/api/generate` devolvió el JSON correcto sin campo de pensamiento observable. Antes de generar cualquier respuesta P1 se cambió a chat; un segundo control confirmó JSON y presencia separada de pensamiento. Se conserva el primer intento en el registro privado de integración, con cero casos P1 generados. No hubo selección de respuestas P1 ni repetición para obtener mejores notas. La [documentación de Ollama](https://docs.ollama.com/capabilities/thinking) distingue `message.content` y `message.thinking`; el [incidente 17544](https://github.com/ollama/ollama/issues/17544) describe un problema afín en otras versiones, sin demostrar su alcance universal.

## Captura y repetición

Cada caso admite un intento y 240 segundos. Se escribe una marca global antes del envío y se persiste el JSON decodificado antes de interpretarlo, omitiendo el texto de pensamiento. Se conserva la respuesta final, incluso truncada o inválida. Una salida de resultado desconocido, interrupción o cambio de modelo impide continuar o repetir el intento sin revisar su estado. Las respuestas terminadas no se regeneran; la reanudación normal procesa solo asignaciones nunca intentadas.

```sh
.venv/bin/python evaluation/experiment/qwen3_characterization.py data/qwen3/p1-reasoning --prepare --snapshot data/experiment/current
.venv/bin/python evaluation/experiment/qwen3_characterization.py data/qwen3/p1-reasoning --control
.venv/bin/python evaluation/experiment/qwen3_characterization.py data/qwen3/p1-reasoning
.venv/bin/python evaluation/experiment/qwen3_characterization.py data/qwen3/p1-reasoning --execute
.venv/bin/python evaluation/experiment/qwen3_characterization.py data/qwen3/p1-reasoning --report
```

La preparación exige carpeta nueva y fuentes coincidentes con el protocolo. Para reproducir la captura ya realizada se necesita el commit de código que declara la evidencia, los originales privados y el modelo fijado; no basta con copiar la última versión de un archivo. El tercer comando solo verifica preparación, sin inferir. P2/P3 se comprueban por hash en la preparación y no se ejecutan por esta ruta.

## Interpretación

Se separan JSON válido, claves exactas, cobertura estructural y coincidencia de valores. La comparación numérica usa tolerancia absoluta 1e-9; las cadenas son literales. Un desacuerdo de representación no demuestra por sí solo un error semántico. Estos recuentos no son Q_IA, revisión humana, ausencia de errores críticos ni calidad general del modelo.

La referencia descriptiva conserva Llama 1/20, Qwen2.5 1/20 y Mistral 19/20. Los originales locales usaron temperatura cero, contexto 4096 y salida máxima 512; este candidato cambia arquitectura, modo, muestreo, contexto y límite. No se atribuye la diferencia al razonamiento de forma aislada ni a igual cómputo. El estado térmico y la carga del equipo no están controlados; los dos controles preceden P1.

`eval_count` se conserva tal como lo informa Ollama; no se infiere un desglose de tokens de pensamiento y respuesta. `/api/ps` informa asignación del modelo cargado, sin medir memoria física residente o RAM disponible. No se adjuntó sensor de energía a este lote. Electricidad, emisiones y coste local completo siguen desconocidos. No se consume API de pago ni se reinician los presupuestos Mistral/Groq.

El núcleo original de 430 inferencias conserva sus generadores y datos. Este lote añade veinte inferencias candidatas y dos controles separados. Cualquier adopción posterior exige un plan anterior a P2/P3, calidad consolidada, costes defendibles, perfiles y comparadores congelados. [Protocolo fijado](qwen3-reasoning-protocol.json).

## Resultado observado

Qwen3 8B Q4_K_M registró veinte intentos en los casos P1 originales de razonamiento: 19 completados técnicamente, 0 truncados y 17/20 coincidencias JSON tipadas. Los originales Llama y Qwen2.5 conservan 1/20 cada uno; Mistral, 19/20. La mediana local fue 64.146 s y Ollama informó 6.18 GB de asignación cargada, sin medir RAM física residente o disponible. Cambian arquitectura, muestreo, contexto y límite de salida: es un contraste exploratorio, sin Q_IA consolidada, igualdad de cómputo ni adopción automática.

[Resultados por caso, hashes y límites](../evidence/qwen3-reasoning.json). Los veinte intentos y los dos controles se cuentan aparte del núcleo original de 430. No se hicieron inferencias externas ni se abrieron resultados P2/P3; la reserva Mistral permanece en 1,020096 € y no equivale a factura.

## Incidencia y cierre del lote

P1-R17 agotó 240 segundos sin respuesta recuperable. Se conserva como desconocido en el denominador veinte y no se repitió. Tras observar que Ollama no tenía modelos cargados se archivó la marca global con un registro de recuperación y se ejecutaron solo P1-R18..20, en diario separado y con fuentes y política originales. El lote tiene diecinueve respuestas válidas, diecisiete coincidencias y un timeout. El informe ordinario se detiene ante este resultado desconocido. La agregación de cierre conserva ambos diarios y no reconstruye respuestas. La pausa y el estado térmico no están controlados.

La verificación retrospectiva de ambos diarios se puede repetir, sin inferencias ni modificaciones, con `.venv/bin/python evaluation/experiment/qwen3_timeout_summary.py`. Comprueba los veinte intentos únicos, los hashes y el resumen conservado; no elimina el resultado desconocido.
