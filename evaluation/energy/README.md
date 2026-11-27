# Energía y contabilidad local

El cálculo posterior a una ejecución local lee los supuestos privados de
`data/local_cost_assumptions.json`. El archivo no se publica y no modifica
las métricas del catálogo de selección. El precio de compra y la tarifa
pueden estar documentados aunque el coste por ejecución todavía sea desconocido.

La traza `execution.local_cost` mantiene separados el coste eléctrico, la
amortización y su suma. La amortización requiere precio de compra, horas de
vida útil activa y fracción de hardware asignada durante la ventana. No se
asume una vida útil ni una fracción cuando faltan esos datos. La duración
contabilizada es la ventana de generación local, con los intentos realizados;
no incluye el agente analizador ni el tiempo fuera de esa ventana.

## Comprobación del sensor en macOS

Se comprobó que el `powermetrics` instalado admite los muestreadores de CPU,
GPU y ANE. El intento sin privilegios fue rechazado y el intento no interactivo
con `sudo` requirió contraseña. Por tanto, no hay muestras reales de potencia
capturadas con este incremento.

El archivo `probe.command` permite una comprobación interactiva de seis muestras
al ejecutarlo en Terminal. Solo la herramienta de Apple recibe privilegios.
El resultado se escribe desde el proceso normal del usuario, con permisos
privados, en una carpeta nueva de `data/energy-probe-*`. No ejecuta modelos,
no descarga software y no cambia configuraciones del sistema. La contraseña
se introduce exclusivamente en la Terminal, nunca en el chat.

Después de la captura se deben inspeccionar las claves, unidades y duración
reales antes de implementar o validar un lector para ese Mac. No existe aún
un lector validado de esta salida. No se extrapola energía de una inferencia
a partir de esta prueba de disponibilidad del sensor.

El manual local de Apple advierte que los valores de potencia son estimados
y pueden ser imprecisos. La energía de CPU/GPU/ANE no equivale al consumo del
ordenador completo en el enchufe: quedan fuera componentes y pérdidas de
alimentación. No se usa automáticamente como energía eléctrica facturable.

## Límites del cálculo

`costing.account_local_run` solo calcula electricidad cuando la evidencia
incluye el límite `whole_device_ac`, procedencia, unidad y una ventana de
muestreo coincidente con la duración contabilizada. Una serie sintética
continúa etiquetada como sintética. La aplicación no recibe lecturas de energía
por formulario ni transforma la latencia en kWh.

Sin energía del equipo completo, el coste eléctrico queda `null`. Sin supuestos
completos de amortización, esa partida queda `null`. El coste completo queda
`null` si falta alguna partida. Un archivo de supuestos inválido no interrumpe
la generación ni introduce precios por defecto: deja un motivo fijo en la
traza sin copiar el archivo o sus mensajes de error.

Verificación:

```sh
.venv/bin/python -m unittest test_costing test_resources -q
/bin/zsh -n evaluation/energy/probe.command
```

Los fixtures de potencia, tarifas y hardware de las pruebas son sintéticos.
Estos controles verifican el cálculo y sus límites; no validan un sensor ni
miden el consumo real del prototipo.
