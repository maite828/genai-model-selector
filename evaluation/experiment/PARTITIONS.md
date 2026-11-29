# P2 y P3: custodia del borrador experimental

Preparación del 30/11/2026, asistida por IA. Se han redactado 25 casos P2 y 75 P3, cinco y quince por familia respectivamente. Con P1 existen 200 enunciados. No se han ejecutado modelos ni completado valoraciones humanas.

## Copia local y compromiso de integridad

Los materiales completos están en `data/experiment/commitment_v3`, excluido de Git. El archivo público `evaluation/evidence/partitions-commitment.json` registra las huellas de los archivos y la submuestra operativa, no los enunciados ni soluciones de prueba. No deben añadirse los archivos de P3 a Git antes de la prueba final. Para reproducir posteriormente el experimento se deberá entregar este material y comprobar sus hashes; el repositorio público por sí solo aún no contiene todo lo necesario.

La versión v1 se conserva. Una revisión semántica asistida sustituyó tres tareas próximas a material anterior en v2; una comprobación separada de código detectó y corrigió una referencia polinómica en v3, antes de cualquier inferencia. Las versiones anteriores no son las vigentes. Los registros de cambios y comprobaciones se conservan localmente.

Se comprobó ausencia de duplicados normalizados de enunciado, identificador y grupo declarado entre las tres particiones y frente a los prompts de desarrollo. Esto **no demuestra independencia semántica**: las fuentes, variantes y mecanismos deben revisarse realmente. Una etiqueta distinta no convierte una variante en un caso independiente. Los casos de código de P3 incluyen mecanismos distintos de los de P1; puede existir cambio de distribución y no se afirmará equivalencia de dificultad sin evidencia.

Los veinte contratos de código de P2/P3 tienen 120 fixtures. Sus resultados se contrastaron con implementaciones de referencia separadas, escritas con asistencia de IA. Esa comprobación no ejecuta código de modelos, no es revisión humana ni acredita que los fixtures cubran todo el contrato. El ejecutor aislado todavía debe adaptarse a los nuevos contratos.

## Submuestra operativa fijada sin resultados

Se fijan los dos primeros identificadores por familia de P3: diez casos, tres estrategias (WSM, B1 y B2), treinta ejecuciones previstas. La regla es determinista y anterior a respuestas/puntuaciones; **no es una selección aleatoria ni se afirma representatividad estadística**. El plan completo se conserva localmente y su hash es público. No se cambian los casos al ver resultados.

## Barreras de uso

`partitions.py` comprueba los materiales, crea una copia nueva y registra hashes. Rechaza sobrescribir una copia anterior. La exportación de solicitudes solo admite P2 y separa las referencias del prompt. No existe aquí una orden para liberar o ejecutar P3. Los ejecutores exploratorios se retiraron del árbol actual y se conservan en el historial. No reutilizarlos para introducir P3 por una ruta de desarrollo.

Los hashes permiten detectar cambios: no son cifrado ni impiden que alguien lea los archivos locales. La separación y el procedimiento evitan su uso accidental por estas herramientas; no sustituyen controles del sistema operativo.

La copia es un **compromiso técnico provisional del material**, no la congelación definitiva del experimento. Antes de capturar formalmente faltan revisión semántica y real de los materiales, aprobación de la rúbrica, configuración de modelos y política de generación fijadas. Antes de abrir P3 faltan además P1/P2, catálogo empírico, límites de normalización, perfil, comparadores e hipótesis congelados. La autorización futura se debe acreditar con la configuración y evidencia reales, no con una casilla marcada por IA.

Las cinco comprobaciones nuevas del procedimiento usan datos sintéticos de prueba que no revelan P3. Se comprueban duplicados entre particiones, cambios de tamaño, prohibición de exportar P3, ausencia de soluciones en la exportación P2, selección operativa independiente de puntuaciones y detección de modificaciones.

## Nota preparada para la memoria

> Se redactaron las particiones de ajuste y prueba, con veinticinco y setenta y cinco solicitudes sintéticas respectivamente, equilibradas por las cinco familias. Se conservaron referencias, criterios de corrección y pruebas predeclaradas de código. Antes de cualquier respuesta de los modelos se fijó una submuestra operativa determinista de diez solicitudes. Los materiales de prueba se mantuvieron fuera del repositorio público y se registraron sus huellas para detectar modificaciones. Este compromiso técnico no equivale a aprobación humana ni a congelación completa del protocolo: la revisión semántica, la configuración y los artefactos derivados de P1/P2 deben cerrarse antes de abrir P3. La ausencia de duplicados exactos no demuestra independencia semántica y la submuestra operativa no se considera aleatoria.

No se ha actualizado el Word en este incremento ni se han declarado resultados nuevos. La preparación de datos se informa separada de su evaluación.
