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

## Ampliación a las cinco familias

`five_family.py` prepara diez variantes sintéticas de desarrollo (`five_family_cases.json`), dos de conocimiento, razonamiento, código, resumen y redacción. Compara respuesta directa con dos etapas (análisis de hasta 1.024 tokens y respuesta de hasta 512) en los dos modelos locales: 40 resultados previstos y hasta 60 llamadas. Alterna el orden de políticas dentro de cada pareja caso/modelo. En JSON se mantiene la decodificación restringida en ambas respuestas finales; en texto y código se conserva el formato solicitado, sin forzar JSON. La plantilla final para texto es una adaptación genérica de la candidata anterior, declarada en el plan.

```sh
.venv/bin/python evaluation/improvement/five_family.py --execute
.venv/bin/python evaluation/improvement/five_family_checks.py data/improvement/RUN
```

El plan incorpora las referencias, seis pruebas por función, tres anclajes y dos comprobaciones de formato de cada caso antes de inferir. Las referencias no se envían al generador. Las respuestas de código solo se ejecutan en la imagen Docker local inmutable, sin red, sin montajes y con límites de recursos; el verificador no ejecuta código generado en el anfitrión. JSON correcto, ejecución completa, pruebas funcionales y fidelidad semántica se informan por separado. La evaluación de los textos se registra como asistencia de IA, sin atribuir revisión humana ni independencia.

No son casos de prueba final ni dos revisiones humanas. Variantes relacionadas con los patrones de P1 y una única semilla sirven para diagnóstico de desarrollo. La comparación cambia toda la política de ejecución, no solo un límite de tokens. No demuestra superioridad general ni calibra por sí sola las métricas del catálogo. La energía y el coste eléctrico siguen sin medirse en este ensayo.

Corte del 28/11: 40 condiciones intentadas, 59 llamadas y 39 respuestas finales; una candidata de razonamiento sin respuesta por análisis truncado. Coincidencias estrictas JSON: 1/8 directa y 2/8 candidata sobre las condiciones previstas. Pruebas de código: 20/24 en cada política; las cuatro variantes de `unique_in_order` solo eliminan duplicados consecutivos y fallan dos pruebas cada una. Las revisiones IA registran mejoras y regresiones de textos, sin atribución humana. Salida total: 1.250 frente a 4.814 tokens; suma de latencias 120,26 frente a 327,89 segundos, con carga/caché no controladas. Se mantiene la respuesta directa como configuración de producción; no se adopta de manera general la candidata. Evidencia: `evaluation/evidence/five-family-development.json`.

Verificaciones del instrumental (sin inferencia ni ejecución de código generado):

```sh
.venv/bin/python -m unittest discover -s evaluation/improvement -q
```

## Calculadora y contratos de salida

`tool_pilot.py` prepara cuatro variantes aritméticas públicas y compara JSON directo, esquema estricto y agente de cálculo con comprobantes: 24 condiciones previstas. `field_tools_pilot.py` es un seguimiento adaptativo que reutiliza las mismas variantes y liga los campos numéricos al resultado del evaluador; no es una validación independiente. Ambos conservan todas las solicitudes/respuestas de Ollama en archivos privados de casos públicos y una traza ordinaria solo con metadatos. Las referencias se utilizan después de generar, nunca como entrada de las herramientas.

```sh
.venv/bin/python evaluation/improvement/tool_pilot.py --execute
.venv/bin/python evaluation/improvement/field_tools_pilot.py --baseline data/improvement/RUN --execute
```

Herramientas: `verification.calculate` interpreta una gramática numérica acotada, sin ejecución arbitraria; `OutputContract` conserva las claves/tipos permitidos por el solicitante; `check_python_contract` comprueba formato, sintaxis y firma sin ejecutar código. Los agentes nativos son experimentales; no se invocan en el flujo ordinario del prototipo. Solo se integró la validación estructural opcional de JSON en la API local/remota. Una expresión bien evaluada no acredita que la fórmula ni sus datos sean adecuados.

Corte: 32 condiciones y 64 inferencias locales; contrato válido 6/8 en JSON simple, 8/8 con esquema, 2/8 con comprobantes y 5/8 con campos calculados. Coincidencia con referencias completas: 0/8, 0/8, 1/8 y 0/8, respectivamente. Se retienen fracasos y abstenciones. El seguimiento se diseñó tras observar el primer piloto; no se infiere superioridad general ni se incorporan estas métricas a la calidad del catálogo. Registro público: `evaluation/evidence/verification-tools-development.json`.
