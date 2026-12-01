# Mistral Large 4 como alternativa remota

Configuración vigente desde el 01/12/2026: `mistral-large-4-0`, `reasoning_effort=low`, `max_tokens=4096`, **sin tope total de gasto configurado**, por petición expresa de la usuaria. El anterior límite de 5 € se conserva únicamente en los protocolos y evidencias históricos. La plantilla pública [mistral.example.json](../config/mistral.example.json) está desactivada y con presupuesto cero; la configuración autorizada y la clave solo se guardan en `data/`, fuera de Git.

El [modelo](https://docs.mistral.ai/models/mistral-large-4-0) y el nivel [low](https://docs.mistral.ai/inference/conversations/reasoning) están documentados por Mistral. `low` sigue generando razonamiento; el límite de salida se comparte entre este y la respuesta final. La integración usa HTTP con las dependencias existentes, sin añadir un SDK.

## Región y privacidad

Se configura `https://api.eu.mistral.ai/v1/chat/completions`. Antes de inferir se consulta `/v1/models` en ese mismo endpoint para comprobar la disponibilidad del identificador; no se cambia al endpoint global automáticamente. El hostname, el modelo y el identificador de respuesta se conservan en la traza.

La [inferencia regional](https://docs.mistral.ai/inference/regional-inference) delimita el procesamiento solicitado. La documentación describe infraestructura EU/EFTA y aclara que región de inferencia, plano de control y retención son cuestiones diferentes. La nacionalidad del proveedor no acredita por sí sola localización o confidencialidad. Los datos internos y sensibles siguen limitados a modelos locales según la política del prototipo.

## Tokens y respuesta

`mistral_adapter.py` extrae solo los bloques `text` y excluye `thinking` del texto devuelto. Conserva `completion_tokens` como total de salida y, cuando vienen informados, los tokens de razonamiento de `completion_tokens_details.reasoning_tokens` o `usage.reasoning_tokens`. Los tokens visibles se derivan como total menos razonamiento, siguiendo el [ejemplo oficial](https://docs.mistral.ai/resources/cookbooks/mistral-reasoning). No se suman otra vez al total. Si el desglose falta, permanece desconocido; no se sustituye por cero ni se cuenta texto para simular una medición del proveedor.

Los contadores deben ser enteros no negativos, el razonamiento no puede superar el total y dos campos equivalentes no pueden discrepar. No se exponen los textos de razonamiento en la respuesta del prototipo ni en la evidencia pública. La captura técnica puede omitir esos bloques, dejando constancia y conservando sus contadores.

## Presupuesto y ejecución

`mistral_setup.py configure` conserva la configuración existente; una instalación nueva parte de presupuesto cero. La acción expresa `mistral_setup.py remove-project-limit` guarda `budget_eur: null`, sin reiniciar el periodo `tfm-mistral-project`. `null` representa ausencia de tope acumulado; no significa coste cero. Se conservan el máximo de reserva por solicitud, el máximo de llamadas por protocolo y el bloqueo de duplicados. El contador persiste en SQLite. Se reserva un máximo conservador antes de cada intento; no se devuelve dinero reservado ante un resultado incierto. Los techos de reserva de 2/6 €/millón de tokens son márgenes de ingeniería, **no tarifas observadas de Mistral ni coste facturado**. Los precios publicados, el recargo regional y la moneda se deben contrastar para cualquier estimación de factura. El coste facturado permanece desconocido sin evidencia de cuenta.

La [tarificación oficial](https://docs.mistral.ai/inference/pricing) distingue entrada, entrada en caché y salida, y muestra un recargo por inferencia regional. El presupuesto de Groq Free y su contador no se modifican. Son perfiles de conexión separados; el modelo externo activo se elige mediante su configuración, sin mezclar el modo Free y el de pago.

```sh
.venv/bin/python mistral_setup.py configure
.venv/bin/python mistral_setup.py models
.venv/bin/python mistral_setup.py smoke --output data/mistral/connection-control
```

La prueba usa un único mensaje público ficticio y registra una reserva. Los resultados experimentales terminados se auditan contra sus fuentes archivadas en Git; un cambio de configuración no autoriza a reanudarlos ni repite llamadas. Las nuevas capturas siguen exigiendo su propio protocolo congelado. Verifica conectividad, identidad de modelo, formato y tokenización informada; no sustituye caracterización de calidad ni P1/P2/P3. Para ejecutar la aplicación con ese perfil: `.venv/bin/python run_mistral.py`. La selección remota ordinaria sigue exigiendo catálogo empírico vinculado.

## Evidencia ambiental

El [ACV publicado por Mistral el 22/07/2025](https://mistral.ai/news/our-contribution-to-a-global-environmental-standard-for-ai/) describe Mistral Large 2 y un escenario de inferencia de Le Chat. Es bibliografía pertinente para discutir límites y transparencia; sus cifras no se trasladan a Large 4, al endpoint europeo o a cada 1000 tokens de este experimento. La [documentación técnica Large 4 v2](https://legal.mistral.ai/documents/Mistral%20Large%204%20-%20Technical%20Documentation%20For%20Downstream%20Providers%20-%20V.2-2.pdf) identifica proveedor y versión, pero no ofrece aquí un factor ambiental medido por solicitud. Emisiones, agua y energía de nuestras llamadas permanecen desconocidas salvo evidencia específica y comparable.

## Resultado verificado en este equipo

El control del 30/11/2026 terminó con HTTP 200, modelo `mistral-large-4-0` y el JSON literal esperado desde `api.eu.mistral.ai`. Informó 57 tokens de entrada y 52 de salida, con 43 de razonamiento y 9 visibles derivados por diferencia. Se consumió un intento y una reserva acumulada de 0,048576 € del límite total de 5 €; el coste facturado permanece desconocido. [Evidencia pública sin credenciales ni razonamiento](../evaluation/evidence/mistral-connection.json). La caracterización posterior de veinte casos P1 de razonamiento está documentada en [MISTRAL.md](../evaluation/experiment/MISTRAL.md); la calidad general y P2/P3 siguen pendientes.

El presupuesto reservado acumulado tras esa caracterización es **1,020096 €**; el importe del control anterior es histórico, no el saldo actual. Las emisiones de estas veinte llamadas permanecen desconocidas.

[Registro del cambio de política de gasto](../evaluation/evidence/mistral-budget-policy.json): retirada del límite, mismo contador y ninguna llamada de API durante el cambio. Los importes de los apartados de resultados son cortes históricos, no saldo disponible.
