# P2/P3: materiales vigentes y custodia

Estado del 30/11/2026: 25 casos P2 y 75 P3, equilibrados por cinco familias. Con P1 hay 200 solicitudes. La revisión técnica fue asistida por IA; se capturaron las 200 asignaciones locales P1, sin inferir P2/P3 ni atribuir revisiones personales a los autores.

## Copia vigente

`data/experiment/current` contiene los tres conjuntos, rúbrica v3, registro de grupos, plan P3-op y compromiso de integridad. Está excluido de Git. El archivo público `evaluation/evidence/partitions-commitment.json` publica hashes y recuentos, sin los enunciados ni soluciones de P3. Para reproducir posteriormente el experimento se debe entregar la copia local y verificar sus hashes; el repositorio público aún no contiene todo el material.

La revisión sustituyó dos casos de P2 y cuatro de P3 próximos a otros por fuente/mecanismo. Se hizo antes de respuestas formales y sin modificar parámetros de generación. El detalle queda en el registro local y el resumen público en `evaluation/evidence/materials-review.json`. Las versiones sustituidas se retiraron de la carpeta activa y quedan recuperables en el historial/copia de respaldo.

## Grupos y límites de la revisión

El registro provisional cubre los 200 casos con 194 grupos. Agrupa explícitamente relaciones dentro de P1, por ejemplo compresión/expansión y variantes de coordinación. No se trasladan esos grupos declarados entre particiones. `partitions.validate_clusters` rechaza grupos que crucen particiones, IDs duplicados o casos sin asignar.

Esto comprueba la coherencia del registro, no descubre todas las relaciones posibles ni valida independencia semántica. La revisión de fuentes/mecanismos se realiza con asistencia de IA, sin validación humana independiente. Compartir género, idioma o instrucciones no basta por sí solo para demostrar reutilización; cambiar nombres o cifras tampoco acredita independencia.

P1 tiene exposición previa de desarrollo declarada. P3 incluye algoritmos más complejos que varias tareas de P1; no se afirma dificultad equivalente ni muestras IID. Los recuentos de casos, grupos y respuestas deben informarse por separado y considerarse al interpretar incertidumbre y generalización.

## Submuestra operativa

Se conservan los dos primeros IDs de cada familia de P3: diez casos y treinta ejecuciones WSM/B1/B2. Los IDs se fijaron antes de respuestas y no se cambiaron en esta revisión. La selección es determinista, no aleatoria; no se afirma representatividad estadística.

## Uso y barreras

`partitions.py` valida materiales y registro de grupos y crea una copia nueva con hashes. No sobrescribe una copia existente. Solo exporta solicitudes P2; no ofrece ejecución de P3. El capturador formal solo admite P1 y la configuración actual. Las versiones anteriores de herramientas permanecen en Git, fuera del árbol activo.

Los hashes detectan cambios, pero no son cifrado, control de acceso ni prueba de aprobación humana. La independencia semántica sigue siendo provisional: el método es objetivo/asistido y no afirma aprobación académica; antes de abrir resultados P3 faltan P1/P2, catálogo, normalización, perfil, comparadores e hipótesis congelados.

Inspeccionar los enunciados para autoría/revisión no equivale a disponer de resultados finales: no se han generado ni utilizado respuestas P3 para ajustar el router. La rúbrica v3 mantiene los pesos Q y evita exigir razonamientos no solicitados en salidas JSON. No se recalculan notas históricas ni se rellenan fichas humanas con ayuda de IA.
