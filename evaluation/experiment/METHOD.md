# Evaluación mediante pruebas objetivas y asistencia de IA

Este protocolo sustituye las dos revisiones personales previstas por comprobaciones objetivas y evaluación asistida por IA, a petición del usuario y antes de capturar P1 formalmente. No afirma que Maite y Arturo hayan puntuado respuestas ni que el cambio esté aprobado académicamente. La autoría, contribuciones y responsabilidad sobre la entrega siguen siendo de los estudiantes.

## Revisión de materiales

Se conservan las verificaciones de estructura de 200 casos, referencias de razonamiento recalculadas (40/40), cobertura alcanzable de los 41 objetos JSON, registro provisional de 194 grupos y versiones identificadas por hashes. La revisión semántica asistida sigue siendo provisional y procede del mismo asistente que participó en la redacción; no es validación experta independiente. Estas limitaciones se mantienen aunque los archivos se congelen para ejecución.

La captura deja de exigir declaraciones de revisión personal. Exige un registro técnico que vincule materiales, rúbrica, configuración y este método, y que compruebe las evidencias disponibles. No se crea una firma, un voto ni un acuerdo humano. Las incidencias o incógnitas no se convierten en aprobaciones.

## Evaluación de respuestas

- JSON y razonamiento verificable: validez, claves, tipos y coincidencia con referencias, con tolerancias y límites declarados. Cobertura y corrección permanecen separadas.
- Código: pruebas predeclaradas en un entorno aislado, incluyendo entradas sin modificar. El ejecutor aislado actualizado sigue pendiente; no se usa un juez para fingir que el código funcionó.
- Respuestas abiertas: rúbrica común y un juez local distinto de los generadores, con identificador, digest, parámetros, instrucciones y salida conservados. La puntuación se denomina **Q_IA**, no calidad validada por personas. Se ocultan al juez nombres de modelo, estrategia y tiempos; esa ocultación no demuestra independencia ni elimina sesgos.
- Se conservan fallos, truncamientos, errores críticos, incertidumbre y denominadores. Sin evidencia suficiente, la puntuación queda desconocida; no se rellena por defecto.

Q_IA mantiene los pesos 0,50/0,25/0,15/0,10 y se presenta junto a las métricas objetivas. No se calcula acuerdo entre humanos, consenso de autores ni equivalencia con preferencias humanas. El catálogo empírico no se considera terminado solo por disponer de una puntuación automática.

## Control del juez

Se ensaya Gemma 3 local, digest `a2af6cc3eb7fa8be8504abaf9b04e88f17a119ec3f04a3addf55f92841195f5a`, distinto de Llama 3.2/Qwen 2.5. El ensayo usa doce respuestas sintéticas con hechos correctos o contradicciones centrales y seis variantes de repetición. Las etiquetas se construyen a partir de fichas cerradas; no son votos humanos ni respuestas P1/P2/P3.

Antes del ensayo se fijaron estos umbrales: 18 salidas con esquema válido, al menos 10/12 clasificaciones correctas, al menos 5/6 controles correctos aceptados, 5/6 errores detectados y 5/6 clases estables al repetir el mismo contenido. No se cambian umbrales ni se repiten selectivamente fallos. Un resultado favorable solo acredita ese control pequeño de corrección/error crítico; no valida todas las dimensiones, familias o preferencias humanas. Si no se supera, el juez no se habilita para producir calidad operativa.

La API y los pesos locales están identificados; la disponibilidad del mismo modelo fuera de este equipo debe demostrarse. No se descargan pesos ni se llaman servicios externos. El ensayo del juez se contabiliza aparte de las 430 inferencias del núcleo.

La investigación documenta sesgos de posición, verbosidad y preferencia del propio juez; ocultar identidades o usar referencias no garantiza eliminarlos ([Zheng et al., 2023](https://arxiv.org/abs/2306.05685), [Wang et al., 2024](https://aclanthology.org/2024.acl-long.511/)). Por ello se informan controles, fallos y limitaciones sin afirmar equivalencia con una evaluación humana.

## Memoria y aceptación académica

El cambio debe figurar en metodología, evaluación, limitaciones y declaración de uso de IA. Los registros anteriores se conservan como evidencia histórica; no se reinterpretan como valoraciones humanas. La adecuación de este diseño a la evaluación académica queda por contrastar con el director. Esto no se presenta como una norma de UNIR ni como una aprobación ya recibida.
