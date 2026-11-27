# Conexion externa intercambiable

**Actualizacion:** se ha seleccionado y probado Groq Free con GPT-OSS 120B.
Ver [guia de Groq](GROQ_FREE.md). El modo generico de pago conserva las reglas
descritas abajo; la excepcion gratuita es explicita, con lista de destinos y cuota.
El registro inicial siguiente corresponde al incremento previo a esta seleccion.

Estado del 27 de noviembre de 2026: implementada y probada **sin llamadas reales**.
Presupuesto autorizado: **0 EUR**. `config/external.json` desactiva la conexion,
no contiene credenciales ni proveedor elegido. La ejecucion local sigue independiente.

## Que queda preparado

- Un contrato de adaptador separa la peticion y respuesta del proveedor de la politica.
- Adaptador HTTP para **Chat Completions compatible**, texto y objeto JSON opcional.
- Endpoint completo configurable, modelo o deployment, autenticacion Bearer o
  cabecera `api-key`, parametro `max_tokens` o `max_completion_tokens`, temperatura
  opcional. No se fuerza un parametro que el modelo no admita.
- Variables de entorno para secretos. No se guardan claves en JSON ni se envian
  al navegador. No se cargan automaticamente archivos `.env`.
- Misma seleccion y filtros; la ejecucion remota requiere datos publicos,
  permiso explicito, analisis local no restringido y candidato remoto admisible.
- Catalogo empirico vinculado por SHA-256 para evitar conectar una ficha sintetica
  a un modelo real. La caracterizacion de ese modelo sigue pendiente.
- Un intento por solicitud, sin reintentos ni cambio automatico de proveedor.
  Errores HTTP, negativas, herramientas, truncamiento y salidas invalidas se
  registran sin guardar contenidos ni mensajes privados del proveedor.
- Tokens devueltos, modelo reportado, tiempos y reserva presupuestaria en la traza.
  Energia, emisiones y coste facturado permanecen desconocidos.
- Revision de configuracion sin red; controles disponibles en `/api/config` y
  en la seccion Conexion externa del catalogo de la interfaz.

No es compatibilidad universal: las APIs nativas Responses, Messages, Gemini,
Bedrock, el streaming, imagenes y herramientas no estan implementadas. Un servicio
con contrato diferente necesita otro adaptador y sus pruebas; el selector WSM
no necesita cambiar. Las variantes de Chat Completions deben validarse con el
modelo y endpoint concretos antes de considerarlas compatibles.

## Revision sin gastar

```sh
.venv/bin/python external.py
.venv/bin/python external.py --config config/external.example.json
.venv/bin/python -m unittest test_external -v
```

Estos comandos no consultan endpoints. Las pruebas interceptan todo el transporte
HTTP y usan respuestas ficticias. El informe no muestra valores de claves.
La plantilla ofrece dos alternativas del mismo protocolo con distinta autenticacion;
son dominios `.invalid`, identificadores de ejemplo y precios desconocidos.
El segundo candidato no pertenece al catalogo por defecto: no puede ejecutarse.

## Elegir y activar mas adelante

La decision se reduce a completar configuracion y evidencia; no a reescribir la app:

1. Elegir un proveedor/modelo que permita la tarea y confirmar su contrato HTTP,
   parametros, region/retencion aplicables y limites de servicio. Registrar sus fuentes.
2. Copiar la plantilla a un archivo local ignorado, por ejemplo
   `data/external.selected.json`, y conservar solo la alternativa elegida.
3. Sustituir `endpoint`, `model`, `candidate_id` y capacidades reales. El endpoint
   es la URL completa de generacion: no se anaden rutas automaticamente.
4. Definir la clave en la variable `key_env`, fuera del repositorio. No introducir
   el valor de la clave en la configuracion ni en la ficha del modelo.
5. Completar la ficha empirica remota en el catalogo: calidad con muestras/fuente,
   coste y criterios activos con evidencia. Su `id` debe ser `candidate_id`.
6. Introducir tarifas en EUR por millon de tokens de entrada y salida y
   `pricing_reference`. Si la tarifa es en otra moneda, documentar conversion y fecha.
   Comprobar que limites de tokens y cargos adicionales encajan en este adaptador.
7. Obtener el hash del catalogo y copiarlo a `catalogue_sha256`:

   ```sh
   TFM_CATALOG_PATH=data/catalogue.selected.json .venv/bin/python -c 'from catalogue import CATALOGUE; print(CATALOGUE.digest)'
   ```

8. Solo con un nuevo presupuesto aprobado, fijar `budget_eur`, un `budget_period`
   identificable y `enabled: true`. Hoy estos valores deben seguir en cero/desactivado.
9. Revisar sin red y arrancar con ambos archivos:

   ```sh
   .venv/bin/python external.py --config data/external.selected.json --catalogue data/catalogue.selected.json
   TFM_EXTERNAL_CONFIG=data/external.selected.json TFM_CATALOG_PATH=data/catalogue.selected.json .venv/bin/python run_local.py
   ```

10. Realizar entonces una prueba real minima y revisar factura/uso antes de lotes.
    La pantalla pide confirmar el envio de la solicitud publica al proveedor.

Cambiar proveedor posteriormente requiere revisar su ficha, tarifas y hash.
No hay un endpoint web para introducir URLs arbitrarias o claves desde solicitudes.

## Presupuesto y limites

En modo `paid`, con 0 EUR, incluso si `enabled` se cambia a true, no se abre el cliente HTTP.
Una clave presente tampoco activa la conexion. Faltas de tarifas, credenciales,
modelo o hash bloquean antes de enviar.

Se reserva, de forma atomica y persistente, el coste estimado del techo completo
configurado de entrada mas la salida maxima solicitada. Esta reserva debe caber
tanto en el presupuesto de la solicitud como en el acumulado del periodo. El libro
`data/remote_budget.sqlite` conserva reservas entre procesos y reinicios y evita
duplicar una misma decision. No se libera una reserva tras un error o timeout.
No borrar ni cambiar el periodo para eludir el presupuesto; un periodo nuevo
corresponde a una nueva asignacion aprobada. La cuenta aplica al mismo archivo
local; otras instalaciones necesitan un libro compartido o limites en el proveedor.

La reserva es una estimacion conservadora segun limites y tarifas declarados,
**no un tope contractual ni una factura**. Cargos adicionales, conversion monetaria,
cambios de tarifa o limites mal declarados pueden invalidar la estimacion. Deben
configurarse tambien los controles de gasto del proveedor. No se afirma que los
tokens por caracteres de la seleccion sean tokenizacion real. El filtro de longitud
externo usa bytes mas un margen y no es valido para todos los tokenizadores.
El coste facturado sigue siendo null hasta contrastarlo con evidencia del proveedor.

## Extension del protocolo

`external.py` define `Adapter.payload()` y `Adapter.parse()`. Para otro contrato,
anadir un adaptador, su identificador permitido en `Provider.protocol` y su registro
en `ADAPTERS`, con pruebas de contrato sin red. No modificar los filtros de privacidad
ni trasladar la autorizacion o el presupuesto al adaptador. No ejecutar herramientas
devueltas por un modelo como parte de la lectura de una respuesta.

Referencias del contrato implementado:
[Chat Completions](https://developers.openai.com/api/reference/resources/chat)
y [HTTPX: transportes de prueba](https://www.python-httpx.org/advanced/transports/).
Estas referencias no acreditan compatibilidad de un proveedor aun no seleccionado.
