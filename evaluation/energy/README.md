# Energía y contabilidad local

El equipo dispone de sensor CPU/GPU/ANE de macOS, no de medidor de enchufe. Sus lecturas son estimaciones parciales del equipo; no equivalen a electricidad facturada ni permiten imputar coste eléctrico completo. Las métricas desconocidas se mantienen como `null`, nunca cero.

## Herramientas vigentes

- `probe.command`: comprobación interactiva breve del sensor.
- `controlled.command` y `controlled.py`: captura sostenida del sensor y carga local acotada.
- `workload.py`: carga y criterios de cobertura predefinidos, separados de P1/P2/P3.
- `analyze.py`: análisis de archivos existentes, preservando el informe original.

Los archivos `.command` se abren con Terminal. Solo la herramienta de Apple recibe privilegios y la contraseña se introduce allí. Los resultados quedan en carpetas nuevas de `data/`, fuera de Git. No se descargan modelos ni se llaman proveedores externos. La captura de factibilidad ya se realizó; no hay que repetirla como sustituto del experimento final.

El lector `energy.py` interpreta potencia de CPU/GPU/ANE en mW y duración en ns, contrasta unidades y coherencia de los campos e integra W × segundos. No duplica la GPU del bloque superior ni rellena muestras ausentes. La cobertura considera solo intervalos completos en la ventana, con margen conservador en los bordes; no extrapola para cubrir tiempo desconocido. Los valores de potencia del sensor no están calibrados físicamente por este trabajo.

## Evidencia actual

La [captura sostenida](../evidence/energy-sustained.json) conserva 240 muestras y dos generaciones por modelo. Las coberturas de los bloques fueron 86,82 % para Llama 3.2 y 96,08 % para Qwen 2.5, por encima del umbral de cobertura previsto. Los bloques tienen distinta duración/salida y orden fijo, con efectos de carga y calentamiento: no constituyen un ranking energético ni resultados finales del TFM.

## Costes

`costing.py` lee `data/local_cost_assumptions.json` y mantiene separadas electricidad, amortización y suma. La tarifa y el precio de compra no bastan para calcularlo todo: faltan energía del equipo completo, vida útil activa y fracción de hardware asignada. La contabilidad observada no completa supuestos faltantes ni modifica el catálogo al leerlos. El [análisis económico separado](../experiment/COSTS.md) utiliza ahora una aproximación autorizada de 20 W y una vida útil de referencia de 6.000 horas; no cambia el coste medido desconocido.

El cálculo de electricidad exige frontera `whole_device_ac`, procedencia, unidad y ventana compatibles. La duración contabilizada de generación puede incluir intentos, pero no el analizador ni tiempos fuera de esa ventana. Un archivo privado inválido deja motivo fijo y valores desconocidos, sin copiar su contenido a la traza. La aplicación no acepta lecturas energéticas arbitrarias por formulario ni transforma latencia en kWh.

## Comprobar sin inferencias

```sh
.venv/bin/python -m unittest test_energy test_energy_reanalysis test_energy_workload test_costing test_resources -q
/bin/zsh -n evaluation/energy/probe.command
/bin/zsh -n evaluation/energy/controlled.command
```

Los fixtures de las pruebas son sintéticos; verifican cálculos y límites, no calibración física ni consumo real de la aplicación.
