# Pilotos de mejora de generación

Estos ensayos de desarrollo comparan cambios reales de ejecución; no modifican las puntuaciones de P1 ni sustituyen la prueba final del TFM.

`pilot.py` congela dos variantes públicas y sintéticas de problemas ya conocidos, las configura con ambos modelos locales y compara la ejecución actual con instrucciones generales de fidelidad y comprobación. Hay ocho llamadas máximas, sin reintentos. Ambos tratamientos emplean generación JSON restringida. El orden de las dos políticas se alterna; una sola semilla y dos casos no permiten inferencia estadística.

`staged.py` es un seguimiento secuencial: primero se resuelve sin imponer JSON y después se genera la respuesta estructurada usando el borrador. Las dos llamadas, sus tokens, sus fallos y sus tiempos se conservan. El borrador no contiene la referencia de evaluación. La comparación con el piloto anterior es exploratoria y adaptativa; no es una comparación confirmatoria independiente.

Ambas herramientas preparan su plan sin ejecutar modelos por defecto. Para ejecutar se añade `--execute`:

```sh
.venv/bin/python evaluation/improvement/pilot.py --execute
.venv/bin/python evaluation/improvement/staged.py --execute
```

Usan exclusivamente Ollama en 127.0.0.1, comprueban que los modelos no sean remotos y contrastan su digest. Las entradas, planes, respuestas originales y resultados quedan en `data/improvement/`, excluido de Git. No se descargan modelos, no se utilizan claves ni servicios de pago, no se ejecuta código generado y no se cambian el catálogo ni la configuración de producción. Un timeout con resultado desconocido detiene la secuencia; no se asume que cancelar HTTP detenga físicamente la inferencia.

La comprobación exige objeto JSON terminado, claves exactas y valores numéricos correctos; rechaza booleanos como recuentos, claves duplicadas y valores no finitos. No asigna Q ni incorpora puntuaciones a las fichas humanas.

Antes de adoptar una política hay que ampliarla a casos de desarrollo diversos, medir su coste total, compararla con la configuración anterior y congelarla antes de abrir la prueba final. Todos los intentos fallidos se conservan. Un resultado favorable en estos dos casos no acredita una mejora general.

## Diagnóstico del presupuesto de análisis

`token_budget.py` compara 512 y 1.024 tokens de análisis, dejando el límite de la respuesta JSON en 512. Repite los dos casos de desarrollo con ambos modelos y alterna el orden de los presupuestos. Son ocho resultados previstos, con un máximo de 16 llamadas, sin reintentos. El plan y sus fuentes se registran antes de inferir; la comparación no reutiliza como observación pareada la ejecución histórica.

```sh
.venv/bin/python evaluation/improvement/token_budget.py --execute
```

La tabla de resultados mantiene cuatro resultados previstos por presupuesto, incluso si no se completa el borrador. Registra ambas etapas, entrada/salida de tokens, tiempos del proveedor y latencia total. Si no se completa la respuesta HTTP o su resultado es desconocido, detiene la ejecución. Conserva un resumen parcial también cuando se detiene. No mide energía ni transforma los tokens en euros. Una mejora en estos dos casos justifica ampliar desarrollo, pero no adoptar una política general ni abrir la prueba final.

Resultado del diagnóstico del 28/11/2026: 512 tokens produjo 2/4 respuestas completamente correctas y dos borradores truncados; 1.024 produjo 3/4 correctas y un borrador truncado. Qwen terminó el segundo borrador con 540 tokens; Llama agotó también 1.024. Se registraron 13 llamadas en total. La suma de tokens de salida pasó de 1.829 a 2.404 y la suma de latencias de llamadas de 93,99 a 130,03 segundos. La carga/caché no permite atribuir causalmente esa diferencia de tiempo solo al presupuesto. Esta mejora parcial queda como candidata de desarrollo; no se integra aún en producción. Véase `evaluation/evidence/token-budget-development.json`.
