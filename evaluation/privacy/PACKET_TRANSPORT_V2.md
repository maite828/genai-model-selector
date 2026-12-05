# Corrección del arranque de la observación de transporte

La primera versión situaba todo el controlador dentro de `sandbox-exec`. En este
Mac el sistema impide ejecutar `sudo` desde ese contexto: el intento comunicado por
la usuaria terminó con EPERM antes de crear `started.json`, arrancar servicios o
generar respuestas. Se conserva el recibo y el fallo de v1; no se atribuye captura.
La comprobación automática previa no había ejercitado esa frontera de privilegios.

## Separación de procesos v2

- El controlador es del usuario normal y está fuera de `sandbox-exec`. Puede iniciar
  el capturador nativo mediante la autorización `sudo -v` dada en Terminal.
- El capturador conserva el filtro de PID/nombre y metadatos de v1. Solo él abre BPF
  con autorización de administrador y solicita bajar al usuario normal con `-Z`.
- La API dedicada y Ollama arrancan cada uno con el perfil `local-only.sb` original
  delante de su ejecutable. Ejecutan con el usuario normal; sus descendientes heredan
  la contención del sistema. El perfil no se modifica ni se eliminan restricciones.
- El controlador añade una guarda de sockets Python que rechaza destinos no
  loopback y resolución de nombres externos. Esta guarda no es contención del sistema
  operativo y se identifica por separado. Sus procesos auxiliares no heredan esa
  guarda Python; el capturador solo lee paquetes y las otras utilidades son locales.
- La API debe demostrar UID normal y EPERM en su control no loopback. También se
  prueba el mismo prefijo de aislamiento con un proceso Python separado; esto no se
  presenta como observación de todos los intentos internos de Ollama.

Los ocho bloqueos, dos controles públicos en receptor local, dos selecciones WSM y
dos generaciones locales máximas son los mismos de [v1](PACKET_TRANSPORT.md).
Persisten sus criterios estrictos de captura positiva, atribución, descartes y
formato. Se utiliza un directorio y recibo v2, sin sustituir el registro anterior ni
P1/P2/P3/P3-op. Las condiciones y límites de inferencia se mantienen. No se invocan
agentes ni proveedores reales y no se leen claves de API.

El alcance es una observación de recorridos concretos bajo contención, no una
certificación de privacidad global, del uso ordinario sin aislamiento o de precisión
independiente del detector. El controlador v2 carece de contención de SO propia;
no se afirma que la guarda Python ofrezca la misma frontera que `sandbox-exec`.

## Lanzador vigente

`network_probe_v2.command` ejecuta primero la comprobación de preparación, solicita
la contraseña en Terminal y lanza el controlador sin encerrarlo en `sandbox-exec`.
El propio controlador añade el perfil únicamente a API y Ollama. No ejecutar el
lanzador v1 para esta pasada. El archivo v1 se conserva como evidencia del fallo.

Las pruebas incluyen la frontera real de permisos en macOS, guardas de destinos,
casos previos del arnés y un ensayo HTTP separado sin captura ni modelos. Preparar
v2 y superar esos controles todavía no equivale a realizar la captura real.
