# Extensibilidad revisada y límites de RNF-04

La revisión identifica los puntos de ampliación y comprueba 18 pruebas existentes
del catálogo y selector. El [recibo](../evaluation/evidence/extensibility-review.json)
fija las fuentes revisadas. No se ha incorporado un criterio nuevo ni demostrado
un sistema de complementos dinámicos.

| Aspecto al añadir un criterio | Cambio necesario |
| --- | --- |
| Significado, unidad y fuente | Añadir campo tipado y evidencia en `catalogue.py`; documentar unidad y método de estimación. |
| Admisión y ausencias | Adaptar validadores y `router.evaluate`; decidir si una ausencia excluye o desactiva el criterio. No sustituirla por cero. |
| Sentido y normalización | Adaptar `router.decide`: actualmente solo calidad se trata como beneficio y los demás como costes. Un nuevo beneficio requiere cambiar esa regla. |
| Pesos y perfiles | Ampliar `CRITERIA`, los tipos de criterios activos, `WEIGHTS` y los vectores asociados; comprobar suma y criterios desactivados. |
| Catálogo empírico | Versionar las fuentes y el catálogo operativo, con datos y supuestos propios. No alterar los recibos congelados de P1/P2/P3. |
| Traza | Añadir valor, procedencia, utilidad normalizada y contribución. La normalización publicada conserva nombres explícitos. |
| Interfaz | Actualizar perfiles, gráfico, etiquetas, unidades y columnas; la interfaz actual enumera tres criterios. |
| Verificación | Comprobar ausencia, valores inválidos, sentido, empates, normalización, pesos, explicación y que ninguna mejora compense privacidad. |

Las pruebas ejecutadas contrastan validación de fuentes y tamaños, rechazo de
valores no finitos, identidad del catálogo, determinismo, límites compartidos,
pesos, ausencia de métricas y restricciones de privacidad. Activar emisiones con
valores desconocidos excluye candidatos; desactivarlas conserva `null` y peso cero.
Son pruebas con datos de ensayo, no mediciones ambientales.

La conclusión es extensibilidad mediante cambios explícitos de código, con puntos
de ampliación documentados. No se afirma que editar un JSON permita añadir
cualquier criterio. Una ampliación real requeriría su propio desarrollo y pruebas.
