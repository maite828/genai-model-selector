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
con `sudo` requirió contraseña. La captura interactiva posterior del usuario obtuvo seis muestras válidas
en unos 6,05 segundos. Es una prueba de disponibilidad del sensor, sin una
inferencia controlada; no constituye una línea base de reposo.

El archivo `probe.command` permite una comprobación interactiva de seis muestras
al ejecutarlo en Terminal. Solo la herramienta de Apple recibe privilegios.
El resultado se escribe desde el proceso normal del usuario, con permisos
privados, en una carpeta nueva de `data/energy-probe-*`. No ejecuta modelos,
no descarga software y no cambia configuraciones del sistema. La contraseña
se introduce exclusivamente en la Terminal, nunca en el chat.

El lector `energy.py` se ha contrastado con esa captura y con pruebas sintéticas.
Lee `processor.cpu_power`, `gpu_power`, `ane_power` y `combined_power` en mW y
`elapsed_ns` en nanosegundos. Contrasta la suma de componentes y la relación
potencia × tiempo con los campos enteros de energía en mJ. Las etiquetas mW
se comprobaron en la herramienta instalada; el [lector original de asitop](https://github.com/tlkh/asitop/blob/main/asitop/parsers.py)
también convierte `combined_power` dividiendo por 1000. Esta comprobación de
formato y unidades no calibra la precisión física del sensor.

La potencia es una media por intervalo: la integración suma W × segundos de
cada muestra, incluida la primera, sin volver a sumar la copia de GPU del
bloque superior. Una muestra ausente o inválida no se sustituye por cero.
No se extrapola energía de una inferencia a partir de esta captura.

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

## Primera versión de la captura controlada de los dos modelos

La primera versión de `controlled.command` arrancaba el controlador con el usuario
normal y solo elevaba la herramienta de Apple. Capturó 120 muestras de un segundo, registra
un periodo previo de cinco segundos y ejecuta tres solicitudes públicas
fijas con cada modelo local instalado. No accede a proveedores externos ni
descarga modelos. Los archivos quedan privados en `data/energy-controlled-*`.

Cada llamada tiene un máximo de 15 segundos y un solo intento. Un resultado
incierto detiene nuevas generaciones. El sensor tiene un límite de 120 muestras;
si el controlador falla antes, puede continuar hasta ese límite. La prueba
es exploratoria y no pertenece a P1, P2 ni P3. El orden es fijo y no permite
comparar eficiencia entre modelos: incluye efectos de carga y calentamiento.

La resolución de las fechas del sensor es de un segundo. El informe solo
integra intervalos enteros dentro de cada fase, añadiendo un margen conservador
de un segundo en cada borde. Declara tiempo cubierto y cobertura, sin escalar
para rellenar los bordes. Ventanas demasiado cortas quedan sin energía.
Las estimaciones pertenecen al conjunto del host durante esos intervalos y
no se atribuyen exclusivamente a Ollama. No son consumo de enchufe ni se
multiplican por la tarifa doméstica para obtener un gasto real.

## Resultado de la primera captura controlada

La captura produjo 120 muestras (121,23 segundos) y seis ejecuciones terminadas,
tres por modelo. El primer lector rechazó dos muestras porque su tolerancia
fija no contemplaba el redondeo independiente de los campos `%g` de Apple.
El lector v2 calcula la cota de redondeo de cada campo con seis cifras
significativas; continúa rechazando discrepancias superiores a esa cota.
Se conservan el informe fallido y los datos originales. El reanálisis se
guarda en un archivo nuevo y no ejecuta más inferencias:

```sh
.venv/bin/python evaluation/energy/analyze.py data/energy-controlled-CARPETA
```

Los bloques de generación duraron unos 3,04 segundos con Llama y 4,75 segundos
con Qwen. Tras los márgenes temporales conservadores, Llama no dispone de
intervalos utilizables y Qwen tiene cobertura parcial. La captura es válida
para comprobar la integración, pero no permite un ranking energético ni
calcular electricidad del ordenador completo. En la evaluación energética
se necesitan cargas sostenidas y sincronización mejor resuelta antes de
atribuir energía por solicitud; repetir este caso corto no resuelve la limitación.

En la comprobación literal de la palabra solicitada hubo 0/3 coincidencias
con Llama y 3/3 con Qwen. La finalización correcta de la generación no se
confunde con seguir exactamente la instrucción. Estos seis casos no estiman
la calidad general ni se incorporan a P1 o al catálogo.

## Ensayo ampliado preparado antes de la siguiente captura

La versión actual de `controlled.command` usa `sustained-energy-v2`. El sensor
registra 240 muestras de aproximadamente un segundo, unos cuatro minutos.
La tarea pública pide desarrollar una explicación para estudiantes sobre
organización de proyectos de software; no reutiliza P1, P2 ni P3.

Cada modelo recibe al menos dos solicitudes. Se continúa hasta alcanzar
20 segundos de actividad, con un máximo de seis llamadas y 90 segundos por
bloque. Cada llamada tiene como máximo 40 segundos o el presupuesto temporal
restante del bloque, sin reintentos ni cambio de modelo. No se añade espera
para aparentar una generación más larga. Un fallo interrumpe las llamadas
de ese bloque y un resultado incierto detiene toda nueva generación.

Antes de esta captura se fijan los criterios operativos: al menos dos llamadas
terminadas, bloque de 20 segundos, diez muestras interiores y cobertura
energética mínima del 80 %. Se registran en `capture_plan`; el reanálisis usa
los umbrales guardados en el informe. No son criterios de precisión física
ni permiten extrapolar el 20 % no cubierto. Si no se cumplen, el informe
señala la limitación y conserva los datos.

La comprobación previa sin sensor terminó correctamente con ambos modelos:
unos 16,35 segundos y 558 tokens con Llama, y 32,07 segundos y 526 tokens
con Qwen. Son observaciones de factibilidad de esta tarea, no resultados
de calidad ni una comparación de eficiencia. En ese corte de preparación todavía no se había ejecutado la captura ampliada.

Se conservan el orden fijo de los modelos y los efectos de carga/calentamiento
en las trazas. No se concluye un ranking energético con este diseño. Tampoco
se convierte la energía estimada de CPU/GPU/ANE en consumo de enchufe ni en
un gasto eléctrico real. Todos los datos originales permanecen fuera de Git.

## Captura ampliada verificada el 28 de noviembre de 2026

La versión sostenida registró 240 muestras durante 242,38 segundos. Se completaron
dos generaciones con cada modelo. El reanálisis del archivo original coincide
con el informe guardado y los hashes del código coinciden con los registrados
al iniciar la captura. Ambos bloques cumplen los criterios operativos fijados
antes de ejecutar el ensayo.

| Modelo | Duración del bloque | Tiempo cubierto | Cobertura temporal | Muestras interiores |
| --- | --- | --- | --- | --- |
| Llama 3.2 | 27,89 s | 24,21 s | 86,82 % | 24 |
| Qwen 2.5 | 52,52 s | 50,46 s | 96,08 % | 50 |

En los intervalos cubiertos, las estimaciones del conjunto CPU/GPU/ANE son
307,33 J y 640,58 J, respectivamente. Son bloques de distinta duración y
salida, con orden fijo y carga/calentamiento; estas cifras no constituyen
un ranking ni se extrapolan a las ventanas completas o a cada solicitud.
La cobertura temporal no es una medida de precisión del sensor ni un intervalo
de confianza.

El [resumen verificable](../evidence/energy-sustained.json) conserva alcance,
criterios, digests, tiempos y limitaciones. Los archivos originales permanecen
en `data/`, excluidos de Git. El ensayo no valida la calidad de las respuestas,
no pertenece a P1/P2/P3 y no modifica el catálogo. El consumo en el enchufe,
el coste eléctrico real y la amortización completa siguen sin determinar.
