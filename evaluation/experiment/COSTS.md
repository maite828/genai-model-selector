# Modelo económico local y sensibilidad

El cálculo económico ya se puede reproducir sobre las 200 solicitudes P1 originales, sin generar nuevas respuestas. Su salida es un **análisis de escenarios**, separado de la contabilidad observada: el coste marginal y el coste completo medidos siguen desconocidos. El catálogo operativo utiliza tasas estimadas verificables; su activación no convierte estos escenarios en costes medidos.

## Datos y supuestos

El precio declarado del equipo es 1.400 €. La tarifa histórica derivada de la factura es 0,1513517709704 €/kWh con los impuestos impresos, excluyendo potencia contratada y otros cargos fijos. La factura y la configuración original permanecen privadas e intactas; esa tarifa no se verifica como vigente el día del experimento.

El protocolo `cost-scenario.json` fija un escenario central de **6.000 horas activas**, equivalente a cuatro años por 1.500 horas/año, valor residual cero y asignación del 100 % del equipo durante cada solicitud. La amortización central es 1.400/6.000 = **0,233333 €/hora activa**. La vida útil, el valor residual y la asignación del equipo son supuestos de modelización; no son observaciones de uso real. No se carga todo el precio del ordenador al TFM ni se usan las 24 horas del día como horas de uso activo.

La sensibilidad cruza 3.000, 6.000 y 9.000 horas activas con potencias hipotéticas de 10, 20 y 40 W. El punto central es 20 W. Estas potencias son escenarios del portátil completo en AC, no mediciones, límites del fabricante ni intervalos de confianza. No se convierten las lecturas parciales CPU/GPU/ANE en electricidad de enchufe.

El equipo consultado mediante una selección de campos de `system_profiler` es MacBook Air, Mac16,12, Apple M4 y 16 GB. No se conservan número de serie ni identificadores personales. La [ficha de Apple del MacBook Air M4 de 13 pulgadas](https://support.apple.com/en-us/122209) sirve para identificar la familia; las especificaciones del adaptador y el consumo de reposo no se adoptan como consumo de inferencia.

## Cálculo y unidades

Para cada duración observada `t`, en segundos:

```text
electricidad del escenario = potencia W × t / 3.600.000 × tarifa €/kWh
amortización del escenario = precio € × t / (3.600 × horas activas de vida útil)
coste completo del escenario = electricidad del escenario + amortización del escenario
```

La frontera incluye la ventana del generador vista por el cliente, con carga y transporte HTTP. Excluye analista y coordinadores, tiempo inactivo fuera de la solicitud, trabajo humano, red y otros gastos. «Completo» se refiere a electricidad y amortización dentro de esa frontera; no es el coste total de propiedad ni el presupuesto completo del proyecto.

Se registran los tokens nativos de entrada y salida por separado. La unidad de planificación usada para normalizar costes es `ceil(caracteres Unicode del prompt/4) + 512`, coherente con la aproximación del selector y la salida máxima del P1 congelado. No son tokens facturados, ni una equivalencia entre tokenizadores. Se publica la tasa agrupada y un máximo ajustado a las observaciones P1; este máximo no garantiza el presupuesto de solicitudes futuras.

## Preprocesamiento y reproducción

`cost_scenarios.py` comprueba el hash del diario original y del material P1. Exige las 200 identidades únicas, ambos digests, duraciones finitas positivas y contadores de tokens válidos. Un dato inválido detiene el cálculo; no se elimina un caso ni se sustituye por cero. Los derivados privados conservan identificadores y hashes, sin copiar solicitudes ni respuestas. No se leen contenidos P2/P3 y no se reutiliza el piloto energético de otras ventanas.

```sh
PYTHONPATH=. .venv/bin/python evaluation/experiment/cost_scenarios.py --output data/experiment/p1_cost_scenarios
```

La carpeta de salida debe ser nueva; la copia vigente ya existe después de ejecutar esta orden. El plan vincula código, protocolo, fuentes y configuración privada por hash. Los originales y sus resultados económicos observados permanecen intactos. [Resumen vigente](../evidence/local-cost-scenarios.json).

Los escenarios se definieron después de observar P1 y antes de abrir P2/P3. No se presentan como hipótesis registradas antes de P1. Usar la misma potencia y amortización en ambos modelos hace que las diferencias dependan del tiempo: la estabilidad de esa ordenación no valida consumos reales distintos entre modelos. El análisis no confirma H1 ni H2.

El alcance de esta entrega se cierra con la estimación económica y su sensibilidad. No se dispone de energía AC asociada a las ventanas de ejecución ni se prevé medirla en esta entrega. El coste medido y las emisiones comparables quedan desconocidos; H2 no es evaluable. La medición ambiental comparable pasa a trabajo futuro. Esta delimitación no modifica las hipótesis, los resultados ni las decisiones ya congeladas de P2/P3.

## Aproximación adoptada y catálogo operativo

El 2/12 el usuario autorizó incorporar un consumo aproximado. Se adopta la referencia de 20 W y se conserva la sensibilidad. `cost_profile.py` conserva la propuesta original con las 200 notas P1 y costes de clase `estimated`. `operational_catalogue.py` verifica sus fuentes, los recibos y los resultados originales antes de activar `config/catalogue.empirical.json`; no abre P2/P3. Para planificación utiliza el máximo observado del coste de escenario por unidad presupuestada en P1: 0,002058 €/1.000 unidades para Llama y 0,008938 €/1.000 para Qwen. Son tasas conservadoras ajustadas a P1, distintas del coste medio y sin garantía fuera de esa muestra.

La propuesta se guarda en `data/experiment/p1_cost_scenarios/catalogue.proposed.json`, junto a un recibo que vincula la selección de calidad y el resultado económico. Sus emisiones quedan desconocidas y el criterio ambiental desactivado. La activación operativa conserva esta base de estimación y sus límites, vincula las notas a los digests originales y transporta los intervalos descriptivos a la traza. En ausencia de emisiones, el perfil equilibrado fija calidad/coste en 0,5/0,5. P2/P3 y la pasada técnica P3-op se completaron posteriormente con sus recibos separados; la activación no convierte el consumo supuesto en medido. [Recibo verificable](../evidence/catalogue-activation.json).


## Cierre del alcance económico

El [recibo de cierre](../evidence/energy-estimation-scope.json) reconcilia los 18 agregados modelo/escenario sobre los 200 tiempos originales sin nuevas inferencias. Los siguientes valores corresponden a **100 solicitudes de cada modelo** y al supuesto central de 20 W y 6.000 horas activas:

| Modelo | Energía estimada (Wh) | Electricidad estimada (€) | Amortización estimada (€) | Suma estimada (€) |
| --- | ---: | ---: | ---: | ---: |
| Llama | 2,667865 | 0,000404 | 0,031125 | 0,031529 |
| Qwen | 5,947916 | 0,000900 | 0,069392 | 0,070293 |

Al cruzar las nueve combinaciones, la suma estimada por 100 solicitudes varía entre 0,020952 y 0,063058 € para Llama, y entre 0,046712 y 0,140585 € para Qwen. Son escenarios de parámetros, no intervalos de confianza. La factura aporta una tarifa histórica: no mide el consumo del experimento. El modelo económico excluye el tiempo de analista y coordinadores y no representa el coste total del proyecto.
