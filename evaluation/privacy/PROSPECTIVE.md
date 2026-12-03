# Prueba prospectiva de privacidad v3

Se fija la política v3 sin modificar sus fuentes ni los experimentos P1/P2/P3/P3-op. El conjunto nuevo tiene 64 casos sintéticos, ocho categorías y cuatro etiquetas protegidas y cuatro negativas por categoría. Las etiquetas describen contenido concreto que sería protegido en uso real, frente a conceptos generales. Se conservan falsos positivos y negativos, sin retocar reglas ni seleccionar casos tras puntuar. Son casos creados con IA después de conocer las reglas; no constituyen una validación externa, humana, ciega o representativa. La separación respecto del desarrollo se comprueba por texto normalizado exacto; no prueba independencia semántica.

El recibo se publica antes de puntuar o ejecutar el transporte. Se informan matriz de confusión, precisión, sensibilidad, especificidad e intervalos Wilson descriptivos del 95 %. El objetivo diagnóstico de cero falsos negativos no demuestra cobertura general incluso si se cumple. No se combinan estos resultados con los 36 casos de desarrollo para elevar la precisión aparente.

La aplicación de políticas se comprueba en 1536 posiciones: 64 casos por tres etiquetas declaradas, dos autorizaciones y cuatro perfiles. Un catálogo de demostración proporciona un remoto con métricas conocidas para que la ausencia de calidad empírica no enmascare el filtro. Se comprueba el motivo de exclusión por privacidad; el referente es la salida real del detector, no la etiqueta del conjunto.

Se ejercita el despacho directo hacia los identificadores Groq/Mistral en 768 posiciones: 64 casos, tres etiquetas y dos autorizaciones, por dos destinos. La llegada al resolutor de credenciales se intercepta antes de leer claves o enviar. Por ello, un falso negativo públicamente etiquetado y autorizado puede mostrar una puerta abierta sin exponer su texto al proveedor. Se distingue esa posibilidad de un envío observado. Se prueban además cuatro decisiones remotas forjadas contra el ejecutor WSM. Los caminos bloqueados deben devolver 409 antes de credenciales y sin intento de conexión.

El control positivo atraviesa el adaptador de proveedor real con una clave ficticia, un mensaje público y un receptor HTTP en loopback. Solo el arnés sustituye el endpoint por ese receptor; no se cambia la validación HTTPS ni la configuración de producción. El receptor debe observar el cuerpo y el monitor Python debe observar la conexión. Esta prueba no usa las API de Groq/Mistral ni mide sus prácticas de tratamiento de datos.

La ejecución se realiza en macOS bajo `local-only.sb`: se deniega salida de red salvo localhost. Dos controles TCP hacia 192.0.2.1:443, en padre e hijo, deben fallar con EPERM antes de las inferencias. Esa dirección de documentación no debe recibir tráfico. Se inicia una instancia hija aislada de Ollama en 127.0.0.1:11435, con cloud deshabilitado y sin podas o descargas. Sus procesos hijos heredan el aislamiento. El Ollama ordinario de 11434 no se reutiliza ni queda cubierto por esta prueba.

Se ejecuta una solicitud interna sintética por cada uno de los dos modelos con digest original, contexto 4096, temperatura 0, semilla 42, salida 64 y un intento de 120 segundos; sin alternativa o reintento. Son dos controles de integración fuera del núcleo de 418 respuestas, sin notas semánticas. Se usa el ejecutor local existente y se conservan terminación, intentos y resultados privados. Se detiene la instancia aislada y sus hijos al terminar.

El monitor Python registra intentos de conexión de su proceso, no paquetes ni sockets internos de Ollama. El sistema operativo contiene la salida de la instancia aislada, pero no se afirma haber observado todos sus intentos ni toda la máquina. La tasa global de envíos no autorizados permanece desconocida. Los intervalos son descriptivos de casos sintéticos y no corrigen el sesgo de autoría.

```sh
.venv/bin/python -m evaluation.privacy.prospective prepare
# Publicar el recibo antes de ejecutar.
/usr/bin/sandbox-exec -f evaluation/privacy/local-only.sb \
  .venv/bin/python -m evaluation.privacy.prospective run
```

La repetición de una prueba empezada se bloquea. Los errores y los resultados desfavorables se conservan; una futura corrección requiere otra versión y no convierte este conjunto en prueba independiente del ajuste.
