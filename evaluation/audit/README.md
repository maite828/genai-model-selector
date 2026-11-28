# Auditoría de instalación e inferencia local

`ollama_inventory.py --hash-weights` consulta la versión local, los modelos y las plantillas; contrasta manifiestos públicos del registro oficial y las huellas completas de los pesos instalados. Lee los archivos en bloques de 8 MiB y no descarga pesos ni cambia modelos o configuración. La parte de proceso/memoria se ejecuta en macOS. Una coincidencia con `latest` corresponde al estado observado del registro en ese momento; se conservan los manifiestos y sus digests para identificar las versiones concretas.

```sh
.venv/bin/python evaluation/audit/ollama_inventory.py --hash-weights
```

`ollama_diagnostic.py` congela cuatro controles y compara `generate-json`, `chat-json` y `generate-unconstrained` con ambos modelos locales. Hay 24 inferencias máximas. La condición no restringida omite el parámetro de API `format`; el prompt sigue pidiendo JSON. El control de literal incluye intencionadamente la respuesta y no es una prueba de calidad. Las referencias aritméticas se utilizan después de generar. No se ejecuta el código que pueda aparecer en las respuestas.

```sh
.venv/bin/python evaluation/audit/ollama_diagnostic.py --execute
```

Los datos completos quedan en `data/audit`, excluido de Git. La auditoría distingue terminación, formato, referencia y análisis secundario de contenido. Los errores no se borran ni se repiten intentos. Un resultado de inferencia desconocido detiene el diagnóstico. Solo se consultan metadatos y documentación externos; la inferencia es local.

Corte del 28/11/2026: Ollama 0.30.10, 16 GiB, mismos ejecutables de servicio/cliente. Pesos, manifiestos, plantillas y sistemas coinciden con los metadatos oficiales para Llama 3.2 3.2B Q4_K_M y Qwen 2.5 7.6B Q4_K_M. El runner informa contexto 4.096 y memoria de modelo en el acelerador. Se completaron las 24 condiciones previstas; 23 generaciones terminaron sin truncamiento. En las ocho parejas JSON, generate y chat dieron texto y número de tokens de entrada idénticos. La copia literal y la suma sencilla funcionan con JSON; la media ponderada falla la referencia completa en español e inglés. Una respuesta libre de Llama/español contiene los cálculos correctos, aunque no cumple el formato pedido; se conserva como observación secundaria, no como acierto del contrato JSON.

No se identificó una instalación corrupta ni un efecto de elegir generate frente a chat en estos controles. Los resultados no prueban ausencia de errores internos ni una causa única de los fallos. La plantilla de Llama sugiere una posible incompatibilidad con el cierre por herramienta de los agentes experimentales, pero su papel causal no se aisló. No se modificó.

La captura P1 previa no registró la versión del servicio Ollama: se conserva ese dato como desconocido para aquella ejecución. La versión actual no se atribuye retrospectivamente. Antes de cada nuevo lote deben guardarse versión de servicio, digests, opciones y política de salida. Resumen público: `evaluation/evidence/ollama-audit.json`.

El inventario permite ahora `--models` seguido de hasta ocho nombres locales con tag. `weights_match` compara contra el manifiesto del tag consultado en el registro en la fecha de la auditoría; un cambio de tag puede dar falso sin acreditar corrupción del archivo instalado. En la comparación de cinco candidatos se resolvió Gemma contrastando su manifiesto local por digest y todas sus capas; no se actualizó el modelo ni se afirmó que coincidiera con el latest remoto.
