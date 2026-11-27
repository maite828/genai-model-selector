# Plan de cierre del prototipo y evaluacion

Fecha: 27 de noviembre de 2026. Presupuesto de API autorizado: **0 EUR**.
Nucleo: dos modelos locales. Ninguna fase requiere llamadas a proveedores de pago.
La ejecucion local conserva costes de electricidad y hardware que deben estimarse.

Este plan convierte las observaciones del director en entregables verificables.
Los estados se actualizan al ejecutar las comprobaciones. No equivale a declarar
terminado el TFM ni a aprobar con antelacion el protocolo experimental revisado.

## Actualización de energía del 28/11/2026

La captura sostenida se ha completado y reproducido: 240 muestras, dos
respuestas terminadas por modelo y cobertura temporal de 86,82 % y 96,08 %.
La evidencia está en `evaluation/evidence/energy-sustained.json`.
Se ha contrastado la instrumentación operativa; no se declara calibración
física, consumo AC del equipo ni comparación experimental de modelos.
Los siguientes trabajos del núcleo siguen siendo calidad empírica y revisión
humana, privacidad independiente y evaluación reproducible. No se repite la
captura de factibilidad como sustituto de esos trabajos.

## Corte histórico: 27/11, objetivo 07/12/2026

La matriz vigente de los 43 compromisos está en [DELIVERY_MATRIX.md](DELIVERY_MATRIX.md).
El incremento 0.3 incorpora un agente local con herramientas y aclaración;
las restricciones y WSM siguen siendo deterministas. Hay 77 pruebas del núcleo,
20 de calibración y 9 del piloto. La revisión de privacidad de desarrollo
obtuvo 17 TP, 4 FP, 12 TN y 3 FN; 864/864 aplicaciones correctas de la política.
Esto no cierra privacidad ni acredita cero envíos indebidos globales.
Se ha medido la sobrecarga del decisor en 1000 pares (mediana 0,396 ms);
no incluye agente, generación ni persistencia. Energía real, calidad consolidada,
P2/P3, validación humana, cobertura y actualización de la memoria permanecen pendientes.
La CI del código 848a19a ha superado instalación limpia, compilación y 106 pruebas
en Ubuntu 24.04; no ejecuta modelos reales.

Las secciones siguientes conservan los cortes históricos; sus estados no
sustituyen la matriz vigente.

## Hitos y dependencias

| Hito | Trabajo | Criterio de cierre | Estado |
| --- | --- | --- | --- |
| H1 Configuracion y entorno | Catalogo JSON validado; procedencia, null, hash; versiones, hardware, digest y parametros locales | Catalogo invalido rechazado; desconocidos no se convierten en cero; snapshot del entorno y dos modelos contrastados | Implementado y probado; entorno y dos modelos contrastados el 27/11; memoria disponible durante lotes por registrar |
| H2 Ejecucion robusta | Validacion de texto/JSON, fin de generacion, intentos limitados, alternativa local admisible, tiempos y trazas | Ningun vacio/truncado como exito; recuperacion solo dentro de las restricciones; timeout sin duplicar generacion incierta; prueba real con ambos modelos | Implementado; 35 pruebas del nucleo, llamadas reales con ambos modelos y generacion JSON desde la interfaz verificadas; recuperacion inducida solo simulada |
| H3 Privacidad verificable | Politicas versionadas, reconocedores con motivo, bateria etiquetada y verificacion de conexiones | Separar detector, filtro y envios; precision, exhaustividad y falsos negativos con denominadores; instrucciones del prompt sin autoridad sobre las reglas | Pendiente; existen reglas y pruebas basicas |
| H4 Perfiles empiricos | Nuevos grupos semanticos P1/P2/P3; puntuacion con procedencia; perfiles por modelo y familia; control de incertidumbre | Veinte casos P1 por familia/modelo; revision de tareas abiertas; piloto excluido; P2 diagnostica; ningun ajuste con P3 | Primera tanda P1 preparada: 25 casos, rubrica y fichas vacias; faltan 75 casos P1 y la captura/valoracion; plantilla empirica aun sin calidad |
| H5 Recursos y contabilidad | Capturar latencia/tokens, separar carga e inferencia; energia con alcance validado; coste marginal y completo | Medidas con unidad, fuente y limites; energia ausente como null; sin ordenar emisiones no estimables; coste local nunca supuesto gratuito | Tiempos de seleccion e intentos implementados; energia y coste real pendientes |
| H6 Experimento reproducible | Congelar protocolo, catalogo y digest; B1 y B2; matriz y ejecuciones operativas; analisis emparejado | Reproducir tablas desde archivos; conservar fallos/abstenciones; separar calidad, cobertura y errores; resultados exploratorios | Pendiente; no se ha abierto P3 |
| H7 Entrega y revision | CI, cobertura de ramas relevantes, instalacion reproducible, capturas actuales, contribuciones y memoria sincronizada | Instalacion limpia; evidencia por requisito; fuentes y autorias revisadas; pendientes declarados | Pendiente; memoria anterior identifica el commit 0.1 y debe conservar ese corte |

Orden: H1 y H2 -> H3 -> H4 y validacion de H5 -> H6 -> H7.
La validacion ambiental empieza temprano para no descubrir su inviabilidad al final.
Cada hito termina con pruebas y un registro local; las mediciones no se sustituyen
por completar una casilla de la memoria.

## Protocolo de trabajo propuesto

- P1: 100 solicitudes nuevas, 20 por familia; 200 respuestas de dos modelos.
- P2: 25 solicitudes nuevas, cinco por familia; 50 respuestas. Diagnostico exploratorio.
- P3: 75 solicitudes nuevas, 15 por familia; 150 respuestas, con decisiones congeladas.
- P3-op: diez solicitudes de P3 por tres estrategias; 30 inferencias nuevas.
- Total propuesto: 430 inferencias. El piloto previo queda fuera de estas particiones.
- Un perfil primario y dos comparadores: B1, mejor admisible por familia en P1;
  B2, menor coste admisible con la misma politica y calidad minima.
- Si no existe evidencia ambiental comparable, congelar explicitamente calidad-coste
  y declarar la limitacion. No eliminar un criterio silenciosamente en cada solicitud.
- Las cifras son una propuesta que debe acordarse antes de construir y abrir P3.
  No se ejecutara un lote final solo por existir este plan.

## Limites del incremento 0.2

La recuperacion sigue siendo una maquina de estados programada. No se afirma
autonomia multiagente por usar LangGraph o reintentar una llamada. La denominacion
final y la necesidad de mas autonomia se resolveran con evidencia y con el director.

El timeout cancela la espera HTTP. No acredita que Ollama haya detenido la GPU.
Por eso, tras timeout, respuesta incompleta o error de transporte, se registra
resultado incierto y se detiene esa solicitud sin lanzar otra generacion.
Las salidas invalidas ya terminadas permiten pasar a otra alternativa local;
las respuestas HTTP transitorias tienen como maximo un reintento por modelo.

Los valores con fuentes declaradas no estan automaticamente auditados. El catalogo
empirico vacio debe abstenerse hasta contar con calidad y coste; la implementacion
de la carga no constituye una caracterizacion realizada.

## Decisiones externas pendientes

- Confirmar con el director el alcance y el titulo acorde a la autonomia demostrada.
- Registrar la revision humana de respuestas abiertas y las contribuciones reales.
- Confirmar acceso a una medicion energetica defendible en Apple M4; de no existir,
  informar la limitacion y mantener la validacion ambiental como escenarios.
- Confirmar fecha de deposito y disponibilidad del equipo para los lotes.
- API remota y SUS quedan fuera del nucleo con presupuesto 0 EUR; no se habilitaran
  ni contrataran servicios automaticamente.

## Ampliacion externa preparada sin gasto (27/11/2026)

El modulo `external.py` ya separa configuracion, adaptador y politica. Esta integrado
en `/api/execute`, con reserva persistente, privacidad y presupuesto comprobados
con transporte simulado. La guia `EXTERNAL_PROVIDERS.md` documenta la seleccion
posterior. Se implementa Chat Completions compatible; otros protocolos requieren
otro adaptador. Conexion real desactivada, API 0 EUR, sin proveedor elegido. Esto
no cierra H4 ni H6 ni incorpora resultados remotos al experimento local.

## Groq Free conectado (27/11/2026)

Seleccionado GPT-OSS 120B, con clave y confirmacion Free locales. Una llamada
real de conexion ha finalizado correctamente. Modo gratuito explicito, limites
persistentes y sin alternativa de pago. Este cambio no cierra H4 ni incorpora
Groq al experimento: su calidad, emisiones y comparabilidad siguen pendientes.

## Primera tanda P1 preparada (27/11/2026)

25 casos publicos sinteticos nuevos, cinco por familia, sin etiquetas de dificultad
no validadas. Se han preparado criterios, seis referencias JSON y 31 fixtures
de codigo; no son pruebas superadas por los modelos. Matriz de 75 respuestas
previstas y dos fichas independientes vacias. Captura, revision humana, ampliacion
a cien casos y P2/P3 siguen pendientes. El preparador no usa red ni la clave.

## Captura exploratoria parcial realizada (27/11/2026)

Ejecutor reanudable y diario de intenciones implementados, con respuestas y
cuadernos anonimizados fuera de Git. Se han capturado 69/75 respuestas: 25 de
Llama, 25 de Qwen y 19 de Groq. Todas terminaron sin truncamiento detectado.
Se difieren seis de Groq por el limite local de 20 intentos diarios compartido
con la prueba de conexion previa. No se ha aumentado la cuota ni el presupuesto.

Las 18 respuestas con referencia JSON son objetos validos; nueve coinciden
completamente con la referencia predefinida. Esto no es Q ni un ranking global.
Pruebas funcionales de codigo y valoraciones humanas siguen pendientes.
P2/P3 no se han abierto y el catalogo sigue sin calidad empirica cargada.

## Propuesta asistida para Maite (27/11/2026)

Preparadas 69 propuestas identificadas como IA y 14 casos prioritarios, sin
validar como Maite ni modificar las fichas de los dos integrantes. Ejecutados
93 fixtures de codigo en Docker aislado: 84 superados. Revision humana de Maite,
revision independiente de Arturo y seis respuestas remotas siguen pendientes.
No se incorpora calidad propuesta automaticamente al catalogo.
