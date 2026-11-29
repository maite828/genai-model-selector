# Conexión externa y Groq Free

El adaptador admite APIs compatibles con Chat Completions (texto y JSON opcional), autenticación Bearer o `api-key`, endpoint y modelo configurables. APIs nativas distintas requieren otro adaptador. La configuración predeterminada `config/external.json` está desactivada. El presupuesto autorizado es **0 €**.

## Groq en este equipo

El preset contempla `openai/gpt-oss-120b`. Una conexión pública fija se verificó en desarrollo; no constituye evaluación de calidad ni confirmación automática del plan vigente.

```sh
.venv/bin/python groq_setup.py
.venv/bin/python run_groq.py
```

La primera orden pide la clave de forma oculta y la confirmación real del plan Free. No la introduzcas en archivos públicos. La configuración y la clave se guardan en `data/`, excluido de Git. El arranque abre el prototipo local; la interfaz permite una prueba explícita con una solicitud pública fija. No usa el texto del formulario de selección.

El modo `free_only` exige plan gratuito confirmado dentro de siete días, endpoint/modelo permitidos y tarifas declaradas cero. Límites locales: 20 intentos diarios, 100 acumulados y 30 segundos entre intentos. No son las cuotas oficiales del proveedor. El contador persistente `data/remote_budget.sqlite` incluye fallos y no debe borrarse para eludir límites. No hay alternativa de pago ni reintento automático; cambiar de plan o dejar caducar la confirmación bloquea la ruta.

La gratuidad depende de la cuenta y las condiciones reales del proveedor; el prototipo no verifica facturación por API. El coste facturado y las emisiones desconocidas no se convierten en cero. La selección ordinaria exige además solicitud pública, consentimiento, análisis compatible y catálogo empírico válido. La plantilla Groq mantiene calidad y emisiones desconocidas; no se inventan puntuaciones para habilitarla.

## Otro proveedor

Partir de `config/external.example.json` y una plantilla de catálogo empírico. Guardar la configuración elegida fuera de Git, indicar la variable de entorno de la clave, endpoint completo, modelo, capacidades, tarifas y fuente. Vincular `candidate_id` y SHA-256 del catálogo empírico. Cambiar un proveedor no autoriza gasto: cualquier modo de pago queda fuera del presupuesto actual.

Revisión de una configuración sin red:

```sh
.venv/bin/python external.py --config data/external.selected.json --catalogue data/catalogue.selected.json
```

El arranque admite `TFM_EXTERNAL_CONFIG` y `TFM_CATALOG_PATH`. Nunca colocar claves en las plantillas, el navegador ni la documentación. Un proveedor incompatible necesita implementación y pruebas específicas.

Referencias del servicio: [plan de cuenta](https://console.groq.com/settings/billing), [claves](https://console.groq.com/keys), [documentación](https://console.groq.com/docs/overview).
