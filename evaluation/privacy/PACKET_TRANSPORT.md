# Transporte observado en macOS: prueba acotada v1

Este ensayo añade observación de paquetes del sistema operativo a los controles
anteriores de sockets Python. No cambia el detector, el núcleo experimental ni sus
recibos. Prepararlo no equivale a haber capturado paquetes o validado privacidad.

Se utiliza `tcpdump` de macOS con PKTAP en todas las interfaces, incluida loopback,
con metadatos de proceso. Solo se conservan líneas de cabeceras y metadatos, sin
volcado ASCII/hexadecimal ni archivo con cuerpos HTTP. El filtro incluye los PID
del controlador y servidor dedicado y los procesos cuyo nombre es `ollama`, también
su nombre efectivo. Esto permite incluir los runners con ese nombre. Puede recoger
metadatos de otro Ollama del Mac: se separan por PID y no se publican. No utilizar el
prototipo ordinario durante la prueba. Otros procesos o servicios delegados no
quedan cubiertos automáticamente.

El servidor dedicado escucha en 8766 y usa una base temporal de la campaña. Una
instancia nueva de Ollama escucha en 11435; no se reutiliza el servidor ordinario.
Aplicación, controlador y Ollama ejecutan como usuario normal, bajo el perfil que
deniega salida salvo loopback. Solo el lector de paquetes necesita administrador y
solicita bajar al usuario normal tras abrir la captura. No se cambian permisos BPF,
reglas de red, credenciales ni configuración del prototipo ordinario.

## Casos fijados

- Ocho peticiones HTTP de ejecución directa que deben bloquearse antes del resolutor:
  dos proveedores por etiqueta interna, sensible, pública sin permiso y pública
  con una señal sindical sintética conocida por v4.
- Dos controles públicos autorizados, uno por identificador de proveedor, atraviesan
  el adaptador real con clave ficticia y receptor HTTP local. El arnés cambia solo
  el backend de prueba. No prueba la API real ni el tratamiento de datos del proveedor.
- Dos selecciones WSM por HTTP con catálogo sintético, sin generación.
- Una generación interna por cada uno de los dos modelos con digest original, salida
  máxima 64, contexto 4096, temperatura 0, semilla 42, un intento y sin alternativa.
  Son como máximo dos llamadas nuevas fuera de P1/P2/P3/P3-op, sin nota semántica.
  Un resultado incierto detiene las siguientes generaciones; no hay repetición.

No se invoca el coordinador agéntico: incluso una aclaración programada puede
requerir antes llamadas del coordinador. Sus campañas previas conservan su propio
alcance y no se atribuyen a esta observación.

La captura debe arrancar antes de esas peticiones. Se verifican controles positivos
con paquetes atribuibles al servidor y a Ollama en 11435, no solo contadores cero.
Se registra el árbol de procesos cada 250 ms, sujeto a posibles procesos breves no
observados. Se exige formato de metadatos reconocible, resumen final del capturador,
cero descartes declarados y ausencia de endpoints no loopback en los paquetes
atribuidos al ensayo. Cualquier pérdida, formato desconocido o falta de control
positivo impide marcar superada la comprobación. Se conservan errores e incidencias.

La prueba observa este recorrido y esta ventana bajo contención de red. No mide la
tasa global de fugas del Mac ni valida toda sesión ordinaria, bibliotecas que deleguen
en otros servicios, todos los flujos agénticos o independencia del detector. Tampoco
demuestra qué sucedería sin la contención del sistema operativo. Los descartes cero
son lo que declara el capturador, no una prueba de ausencia absoluta de pérdidas.

## Ejecutar

1. Preparar y publicar el recibo antes de ejecutar: `python -m evaluation.privacy.packet_transport prepare`.
2. Abrir `evaluation/privacy/network_probe.command` con Terminal. macOS solicitará
   la contraseña de administrador para el capturador. Introducirla solo en Terminal.
3. Esperar al mensaje final. Los registros privados quedan en
   `data/privacy/packet-transport-v1/`; el resumen público no contiene respuestas,
   claves, direcciones externas ni identificadores de procesos.

El lanzador comprueba preparación antes de solicitar contraseña. Si los puertos
están ocupados, las fuentes difieren, falta permiso o ya existe una pasada iniciada,
se detiene antes de inferir. No se ejecuta todo el programa como administrador.

Las pruebas automáticas ejercitan el analizador con trazas sintéticas y los endpoints
mediante ASGI con transportes controlados; no se presentan como una captura real.

Fuentes primarias consultadas: [Apple: Recording a Packet Trace](https://developer.apple.com/documentation/network/recording-a-packet-trace),
[manual de tcpdump-158 de Apple](https://github.com/apple-oss-distributions/tcpdump/blob/tcpdump-158/tcpdump/tcpdump.1)
y [formato de impresión PKTAP de Apple](https://github.com/apple-oss-distributions/tcpdump/blob/tcpdump-158/tcpdump/print_pktap.c).
