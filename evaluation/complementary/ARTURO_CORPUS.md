# Corpus público complementario recibido de Arturo

El banco se incorpora el 6 de diciembre de 2026 como material complementario del
TFM. No sustituye P1/P2/P3/P3-op ni modifica sus respuestas, pesos, umbrales o notas.
La propuesta de tres familias y tres modelos del documento recibido no se adopta
como si fuera el experimento ejecutado de cinco familias y dos generadores.

## Material recibido y comprobaciones

Los originales privados están en `data/complementary/arturo-2026-12-06/`. El
manifiesto vincula cada fichero con SHA-256, el ZIP recibido y la memoria de Arturo.
Las particiones propias de este corpus, llamadas también P1/P2/P3, pertenecen a
este banco independiente y no deben mezclarse con los identificadores del núcleo.

- 315 preguntas: 90 de caracterización, 45 de validación, 150 de prueba y 30 de piloto.
- 105 preguntas por fuente: Global-MMLU, MGSM y MBPP sanitized.
- 315 identificadores únicos; sin referencias de fuente ni enunciados originales
  exactamente repetidos. No es validación de independencia semántica. Los campos
  de familia semántica están vacíos en 313 casos; variantes y plantilla, en 315.
- 315 etiquetas finales coincidentes con los JSONL. El LEEME declara kappa 0,88,
  pero no aporta las dos anotaciones originales: ese valor no está verificado.
- 105 archivos Python, 318 funciones de prueba y sintaxis válida. Los ensayos de
  referencia de los 30 ejercicios de código de P1 y los diez de piloto superaron
  122/122 comprobaciones en la imagen fijada del proyecto, sin red ni credenciales.
  Es calibración del instrumento, no calidad de respuestas de modelos.

El diagnóstico del detector v4 se limita a P1 y piloto (120 preguntas). Se declara
cada solicitud pública y autorizada para observar la señal sin el efecto de la
etiqueta explícita. Frente a las etiquetas suministradas: TP 60, FN 0, FP 4, TN 56.
Los desacuerdos son PIL-CON-09, PIL-RAZ-09 y RAZ-074 (regla email) y COD-037
(spanish_phone). Se conservan sin reajustar las reglas sobre este conjunto.
No se han ejecutado detector, soluciones o generadores sobre P2/P3. Sus controles
son automáticos de estructura, recuentos, referencias, duplicados exactos y sintaxis;
los textos P3 no se han revisado semánticamente. No equivale a reserva criptográfica
ni permite afirmar que ningún programa haya leído sus bytes.

## Repetir la auditoría sin inferencia

```sh
.venv/bin/python -m evaluation.complementary.arturo_corpus
```

La orden es de solo lectura y bloquea conexiones Python. Recalcula la integridad,
los recuentos y las predicciones sobre los 120 casos y concilia los registros de
calibración existentes sin ejecutar de nuevo sus soluciones. En un clon público
sin los originales devuelve `ready: false`; no inventa resultados a partir del
recibo agregado. El recibo público está en `evaluation/evidence/arturo-corpus.json`.
La copia privada conserva el manifiesto y las salidas originales de la revisión.
No usar Python `-O`: la auditoría utiliza aserciones y no es una frontera de seguridad.

Se comprobaron tres controles técnicos: originales ausentes, alteración de un
fichero y duplicación de un identificador aun actualizando su huella. Los dos últimos
se rechazan. No se suman estas comprobaciones a las 468 pruebas del corte funcional
f221b28 ni a las 21 pruebas del instrumental de transporte 22b6335.

## Procedencia y límites

Las fichas de origen consultadas el 6 de diciembre indican Apache 2.0 para
[Global-MMLU](https://huggingface.co/datasets/CohereLabs/Global-MMLU), CC BY-SA 4.0 para
[MGSM](https://huggingface.co/datasets/juletxara/mgsm) y CC BY 4.0 para
[MBPP](https://huggingface.co/datasets/google-research-datasets/mbpp). El ZIP identifica
registros y separa enunciado original de la modificación con datos ficticios o
señuelos. Faltan revisión fijada de las fuentes y script/semilla de selección;
no se certifica el cotejo íntegro con las bases externas. Una publicación del corpus
requiere conservar atribuciones, avisos y condiciones específicas; no hereda sin más
la licencia del código. Los textos y soluciones permanecen fuera del repositorio.

El acuerdo entre autores, la evaluación independiente del detector y el transporte
son evidencias distintas. Esta integración no acredita revisiones personales,
consenso humano, H4 global, medición eléctrica ni mejora general de calidad. No usa
LLM o API de pago. Una nueva evaluación de generadores necesita protocolo propio,
recursos y reglas fijadas antes de usar su prueba; no debe reconstruirse el núcleo
original para obtener un resultado más favorable.
