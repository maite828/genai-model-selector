# Groq Free: conexion seleccionada

Fecha: 27 de noviembre de 2026. Modelo: `openai/gpt-oss-120b`.
La cuenta fue confirmada por el usuario como **Free**, con captura del plan actual.
La clave se conserva solo en `data/groq.key`, con permisos 0600 y excluida de Git.
Nunca introducir una clave en un documento del TFM, comando compartido o repositorio.
Si una clave se comparte en un chat, sustituirla en Groq y repetir la configuracion.

## Estado comprobado

Una llamada real a traves del prototipo, con una solicitud publica fija:

- HTTP 200, finalizacion `stop`.
- Respuesta JSON con la propiedad `estado` y valor `LISTO`.
- 109 tokens de entrada y 30 de salida reportados por Groq.
- 388,688 ms en la llamada observada. No es una comparacion de velocidad.
- Presupuesto API configurado: 0 EUR. Tarifas cero condicionadas al plan Free.
- El coste facturado no ha sido verificado: se conserva como null, igual que energia
  y emisiones. La gratuidad de la API no implica ausencia de impacto ambiental.
- Evidencia local, sin clave ni contenido: `data/verification-groq/connection.json`.

Esto verifica conectividad y formato, no calidad empirica ni el experimento del TFM.
El selector sigue con catalogo de demostracion. No se han asignado puntuaciones
inventadas a Groq para forzar su seleccion. `config/catalogue.groq.template.json`
deja calidad y emisiones desconocidas y debe abstenerse hasta completar los perfiles.
La prueba de conexion se registra separadamente y no usa puntuaciones WSM.

## Arranque en este ordenador

```sh
.venv/bin/python run_groq.py
```

Abrir http://127.0.0.1:8765 y entrar en **Catalogo > Probar conexion gratuita de Groq**.
El boton usa exclusivamente una solicitud publica fija; no envia el contenido del
formulario de seleccion. Detener el servidor anterior si ya ocupa ese puerto.

## Configurar otro equipo o sustituir la clave

1. Mantener la cuenta en Free; comprobarlo en
   [Billing](https://console.groq.com/settings/billing).
2. Crear la clave en [API Keys](https://console.groq.com/keys).
3. Desde la carpeta del proyecto:

   ```sh
   .venv/bin/python groq_setup.py
   ```

   La clave se introduce oculta. La confirmacion de Free queda fechada localmente.
   No se realiza ninguna llamada de red durante esta configuracion.
4. Arrancar con `run_groq.py`. Si se reemplaza la clave, reiniciar el servidor.

La configuracion generica del repositorio sigue desactivada. El preset publicable
`config/groq.free.json` no contiene clave ni confirmacion de cuenta. La configuracion
activa de este equipo se guarda en `data/groq.external.json`, tambien ignorada.

## Controles de 0 EUR

- Modo `free_only`; presupuesto exactamente cero; tarifas declaradas de entrada y
  salida exactamente cero, con referencia del plan gratuito.
- Solo se permite el endpoint de chat de Groq y `openai/gpt-oss-120b`. Cambios de
  modelo, dominio, autenticacion o tarifas bloquean la llamada. No hay alternativa
  de pago ni cambio de proveedor automaticos.
- Confirmacion de cuenta Free con fecha y validez de siete dias. Si cambia el plan
  o se usa otra cuenta, detener la conexion y revisar la configuracion.
- 20 intentos al dia, 100 acumulados, intervalo minimo de 30 segundos; valores
  iniciales de nuestro prototipo, no cuotas concedidas por Groq.
- El contador persistente comparte el libro `data/remote_budget.sqlite`. Cuenta
  tambien fallos y timeouts antes de enviar y no se reinicia al arrancar otra vez.
  No borrar el libro ni cambiar de instalacion para eludir los limites.
- Un intento, sin reintentos automaticos. Un 429 se registra y se detiene.
- Entradas de hasta 2048 tokens declarados, comprobacion previa por bytes y margen;
  salida maxima configurada de 1024 tokens. La prueba fija permite 512 tokens.
- La seleccion ordinaria mantiene privacidad, consentimiento y catalogo empirico
  vinculado por hash. Una prueba de conexion no habilita solicitudes privadas.

La confirmacion de Free procede del usuario: la API no ha acreditado automaticamente
el plan de facturacion de la clave. Una cuenta cambiada a pago podria facturar el
mismo modelo. Estos controles locales no sustituyen mantener la cuenta en Free ni
los limites del proveedor. Las cuotas del proveedor son compartidas con otros usos
de la cuenta y pueden cambiar; un error no activa ningun plan de pago.

## Fuentes revisadas

- [Limites Free](https://console.groq.com/docs/rate-limits).
- [API de chat y parametros](https://console.groq.com/docs/api-reference).
- [Modelo GPT-OSS 120B](https://console.groq.com/docs/model/openai/gpt-oss-120b).
- [Planes y facturacion](https://console.groq.com/docs/billing-faqs).
