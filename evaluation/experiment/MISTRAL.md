# Caracterización de Mistral en razonamiento público

La ampliación comienza con los veinte casos originales `P1-R01` a `P1-R20`. El protocolo público `mistral-reasoning-protocol.json` y el capturador se fijan antes de recibir respuestas Mistral de estos casos. Se mantienen los enunciados literales y sus referencias; no se incorporan aclaraciones desarrolladas después de observar los fallos locales. La selección de la familia sí es posterior a ese diagnóstico y se declara como desarrollo exploratorio.

Cada caso debe estar marcado como público y sintético y superar el detector local. El `allow_remote=false` del material original describe su captura local y no se edita. La autorización de esta ampliación pública se registra por separado en el protocolo. No se envían respuestas de referencia, claves, casos internos/sensibles ni contenidos P2/P3. Estos últimos solo se verifican por hash al preparar la copia.

Se conserva `mistral-large-4-0`, endpoint `api.eu.mistral.ai`, razonamiento `low`, temperatura 0, JSON, salida máxima 4096 y límite de 120 segundos. No hay mensaje de sistema añadido, herramientas, repetición ni alternativa de proveedor. El límite remoto incluye razonamiento; el local original fue 512 tokens de salida. El contraste describe esas configuraciones de despliegue, sin atribuir superioridad causal a igual cómputo o velocidad.

## Ejecución y presupuesto

La preparación crea una carpeta nueva con plan, veinte casos, asignaciones, hashes de fuentes, material original y diario local previo. La clave y la configuración privada siguen fuera de Git. La ejecución exige la misma configuración y fuentes; no se continúa si cambian. La orden predeterminada verifica archivos sin inferir:

```sh
.venv/bin/python evaluation/experiment/mistral_characterization.py data/mistral/p1-reasoning --prepare --snapshot data/experiment/current
.venv/bin/python evaluation/experiment/mistral_characterization.py data/mistral/p1-reasoning
.venv/bin/python evaluation/experiment/mistral_characterization.py data/mistral/p1-reasoning --execute
.venv/bin/python evaluation/experiment/mistral_characterization.py data/mistral/p1-reasoning --report
```

El periodo de presupuesto permanece `tfm-mistral-project`, con 5 € para todo el proyecto. Los veinte intentos reservan como máximo 0,971520 € según los techos ya configurados; no son tarifas observadas ni coste facturado. Una posible ampliación completa de cuarenta intentos reservaría como máximo 1,943040 €, sin incluir el control de conexión ni otros usos del presupuesto. No se borra el contador y Groq Free mantiene sus cuotas.

La ejecución escribe intención y marca global antes de enviar. Guarda el JSON decodificado del proveedor antes de puntuarlo, omitiendo expresamente los bloques de pensamiento y conservando texto final y uso informado. Los truncamientos mantienen el texto recibido. Un timeout, interrupción, cambio de modelo o resultado desconocido detiene la captura y deja una marca para recuperación; no se repite el intento. La continuación normal procesa solo asignaciones nunca intentadas.

## Comprobación y límites

Se usa el comparador tipado JSON existente: tolerancia numérica absoluta 1e-9, sin tolerancia relativa; cadenas literales y listas ordenadas. Se informan objeto válido, campos entregados con tipo, claves exactas y coincidencia de valores por separado. Una cadena distinta puede ser equivalente y no se etiqueta automáticamente como error semántico. Ninguna coincidencia se transforma en Q_IA, consenso humano o evaluación de todos los errores críticos.

Los veinte resultados se contrastan descriptivamente con las respuestas locales P1 originales y sus hashes. Se informa por separado la exposición previa de los casos. Las notas del juez remoto de respuestas abiertas pertenecen a otro proceso; no se mezclan con esta captura ni se usa Mistral para puntuar sus propias respuestas.

Este incremento añade veinte llamadas de generación y deja intactas las 430 del núcleo local. La eventual extensión P2 de cinco y P3 de quince sigue sin ejecutarse y necesita planes propios antes de abrirla. El catálogo de demostración no se sustituye automáticamente. Energía, emisiones y coste facturado permanecen desconocidos. La conexión europea no acredita por sí sola retención o soberanía integral; véase [integración y fuentes oficiales](../../docs/MISTRAL.md).
