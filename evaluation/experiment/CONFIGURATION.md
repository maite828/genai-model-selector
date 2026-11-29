# Configuración técnica de la caracterización local

Fijación técnica del 30/11/2026. Archivo: `local-protocol.v1.json`. No sustituye la revisión de materiales ni congela por sí sola todo el experimento.

## Parámetros fijados

| Elemento | Valor |
| --- | --- |
| Servicio observado | Ollama 0.30.10, solo `127.0.0.1:11434` |
| Generador A | Llama 3.2, 3.2B, Q4_K_M, digest `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72` |
| Generador B | Qwen 2.5, 7.6B, Q4_K_M, digest `845dbda0ea48ed749caafd9e6037047aa19acfcfd82e704d7ca97d631a0b697e` |
| Contexto / salida máxima solicitados | 4096 / 512 tokens |
| Temperatura / semilla solicitadas | 0 / 42 |
| API y formato | `/api/generate`; JSON solo si el caso exige objeto JSON; sin esquemas con soluciones |
| Mensaje de sistema personalizado | Ninguno; plantilla/sistema/parámetros del modelo identificados por hash |
| Conservación solicitada del modelo cargado | `keep_alive=5m`; no garantiza residencia real |
| Calentamientos adicionales | Ninguno; registrar carga y tiempos disponibles |
| Caracterización prevista | Un intento por asignación, sin fallback ni repetición selectiva, límite total de 120 s por intento |
| Orden previsto | Casos por identificador; A/B y B/A alternados entre casos |

Los digests y hashes de plantillas observados coinciden con la inspección actual; no se han vuelto a descargar ni sustituido pesos. La integridad completa de pesos se auditó previamente, no se vuelve a afirmar como una lectura completa nueva. No se seleccionó Gemma por sus puntuaciones de desarrollo. Las opciones se eligieron antes de respuestas formales de P1/P2/P3 y mantienen la política usada en desarrollo.

El límite de 120 segundos pertenece a la captura directa de caracterización. La aplicación mantiene su recuperación independiente: 90 segundos por intento y 180 de pared, con sus restricciones. No se ha modificado esa política. El capturador formal deberá aplicar el límite completo, registrar intención antes de enviar, conservar resultados inválidos/truncados y detenerse ante un intento interrumpido de resultado desconocido; este incremento no implementa todavía ese capturador.

Las 200 asignaciones son entradas preparadas, no llamadas realizadas. El orden equilibra qué modelo va primero (50 casos cada uno); no es aleatorización ni controla temperatura, carga o efectos de mantener ambos modelos residentes. Los tiempos de carga no se presentarán como tiempo puro de inferencia. Una semilla y temperatura fijas no garantizan texto idéntico entre plataformas o versiones.

## Analizador y alcance operativo

Se identifica como referencia el analizador local Qwen 2.5 con política de cinco pasos, ocho llamadas de herramientas, 120 segundos y 256 tokens de salida, familia declarada. Se registra el hash de `agent.py`. El analizador no se invoca en la caracterización directa: P1 necesita observar ambos generadores, no solo la elección del selector. Esto no acredita aún su validación operativa ni congela el catálogo, la normalización o los comparadores de P3.

## Preparación y comprobación

```sh
.venv/bin/python evaluation/experiment/configuration.py --observe
.venv/bin/python evaluation/experiment/configuration.py --observe --prepare data/experiment/p1_capture_prepared_v1 --snapshot data/experiment/commitment_v3
```

La primera orden solo consulta metadatos locales (version/tags/show). La segunda exige una carpeta nueva; la copia indicada ya existe tras este incremento y no debe sobrescribirse. No hay opción `--execute`. Se comprueba la configuración, los hashes de material/rúbrica y la concordancia de los compromisos local y público. Se leen bytes de P2/P3 para verificar sus hashes, sin cargar sus casos ni exportar sus enunciados.

Se exportan una copia de P1, rúbrica, configuración, observación de metadatos, manifiesto y 200 solicitudes. Las soluciones solo están en el material de referencia, nunca añadidas al payload de generación. El manifiesto mantiene `formal_execution_allowed=false` y pendientes explícitos: revisión real de materiales/rúbrica, revisión semántica, cierre del protocolo y conexión del capturador formal. No se infiere aprobación de autores ni de director.

## Nota preparada para la memoria

> Se fijó una configuración técnica de caracterización para dos generadores locales, identificando sus digests, cuantización, versión de Ollama y huellas de plantilla, sistema y parámetros. Se mantuvo un contexto solicitado de 4096 tokens y una salida máxima de 512, con temperatura cero y semilla 42. Se prepararon doscientas asignaciones P1 con orden alternado de los generadores y sin referencias de solución en las solicitudes. Esta preparación no constituye ejecución experimental: permanecen pendientes la revisión real de los materiales, el cierre del protocolo y la conexión del capturador. Las verificaciones actuales consultan únicamente metadatos y no acreditan por sí solas privacidad integral, igualdad térmica ni determinismo del texto generado.

El Word vigente no se ha modificado en este incremento.
