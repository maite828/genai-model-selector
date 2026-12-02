# Comprobación operativa P3-op

Se conserva la submuestra `p3-op.plan.json`, comprometida antes de las inferencias: los dos primeros identificadores lexicográficos por familia y WSM/B1/B2. Sus treinta posiciones contienen doce abstenciones y dieciocho llamadas locales admisibles. No se eligen casos según resultados. La liberación operativa es posterior a observar P3 y registra esa exposición.

El nuevo adaptador experimental de LangGraph vuelve a ejecutar `p3_policy.select`, exige igualdad con las decisiones originales y despacha el destino correspondiente. Los datos del grafo excluyen referencias, soluciones y notas. La familia viene dada por el conjunto; no se invoca el analista LLM opcional ni los coordinadores. No se presenta esta prueba como validación integral de agentes o de la interfaz interactiva, que conserva su normalización P1.

Se ejecutan casos en orden lexicográfico y, por caso, se rota WSM/B1/B2 según el índice módulo tres. Se heredan modelos, digests, cuantización, contexto 4096, temperatura 0, semilla 42, salida 512, un intento y 120 segundos. Sin calentamiento, caché de respuestas, reparación, recuperación o repetición selectiva. WSM y B1 efectúan llamadas separadas aunque el destino coincida. Las cachés internas de Ollama no se controlan. Se comprueba metadatos antes y después; un resultado incierto o un cambio bloquea nuevos lotes y conserva el marcador de intento.

La liberación y las treinta asignaciones se guardan antes de cualquier llamada operativa y se publica el recibo. Cada posición conserva selección, estado, tiempo total de invocación del grafo, tiempo del servicio de selección, sondeos, inferencia y contadores del proveedor. El tiempo total excluye compilación del grafo y auditoría entre registros; incluye los sondeos dentro del despacho. Las abstenciones no tienen tiempo de generación ni energía ficticios. El diario privado conserva las respuestas; el resumen público solo agrega métricas.

Se informa el denominador completo, terminación, formato, fallos y abstenciones. No se copian las notas de la matriz a estas nuevas respuestas; su calidad semántica permanece desconocida. No se ejecuta código generado. No se estiman variabilidad entre réplicas, superioridad, ahorro monetario medido o consumo AC. La carga de fondo y los estados de carga/caché del proveedor no están aislados. La sobrecarga pura del grafo mantiene su estudio separado y su corte histórico; esta ejecución no la reemplaza.

```sh
.venv/bin/python -m evaluation.experiment.p3_operational prepare
# Publicar el recibo antes de ejecutar.
.venv/bin/python -m evaluation.experiment.p3_operational inspect
.venv/bin/python -m evaluation.experiment.p3_operational run --limit 5
.venv/bin/python -m evaluation.experiment.p3_operational export
```

La consulta del estado es de solo lectura y no genera inferencias. Reanudar solo procesa identidades nunca intentadas; los archivos de liberación y resultados no se sobrescriben.
