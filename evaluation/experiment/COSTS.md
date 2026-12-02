# Modelo económico local y sensibilidad

El cálculo económico ya se puede reproducir sobre las 200 solicitudes P1 originales, sin generar nuevas respuestas. Su salida es un **análisis de escenarios**, separado de la contabilidad observada: el coste marginal y el coste completo medidos siguen desconocidos. No se crea un recibo de aceptación de costes ni se activa el catálogo.

## Datos y supuestos

El precio declarado del equipo es 1.400 €. La tarifa histórica derivada de la factura es 0,1513517709704 €/kWh con los impuestos impresos, excluyendo potencia contratada y otros cargos fijos. La factura y la configuración original permanecen privadas e intactas; esa tarifa no se verifica como vigente el día del experimento.

El protocolo `cost-scenario.json` fija un escenario central de **6.000 horas activas**, equivalente a cuatro años por 1.500 horas/año, valor residual cero y asignación del 100 % del equipo durante cada solicitud. La amortización central es 1.400/6.000 = **0,233333 €/hora activa**. Son decisiones de modelización del asistente, no observaciones ni declaraciones de vida útil de los estudiantes. No se carga todo el precio del ordenador al TFM ni se usan las 24 horas del día como horas de uso activo.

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

Para cerrar el coste empírico falta energía total asociada a las ventanas de ejecución, o adoptar expresamente otro estimador y justificar su error. El sensor actual solo cubre parte del sistema. Hasta entonces permanecen desconocidos el coste medido y las emisiones comparables; P2/P3 conservan sus requisitos de costes, catálogo y congelación final.

## Aproximación adoptada y catálogo operativo

El 2/12 el usuario autorizó incorporar un consumo aproximado. Se adopta la referencia de 20 W y se conserva la sensibilidad. `cost_profile.py` conserva la propuesta original con las 200 notas P1 y costes de clase `estimated`. `operational_catalogue.py` verifica sus fuentes, los recibos y los resultados originales antes de activar `config/catalogue.empirical.json`; no abre P2/P3. Para planificación utiliza el máximo observado del coste de escenario por unidad presupuestada en P1: 0,002058 €/1.000 unidades para Llama y 0,008938 €/1.000 para Qwen. Son tasas conservadoras ajustadas a P1, distintas del coste medio y sin garantía fuera de esa muestra.

La propuesta se guarda en `data/experiment/p1_cost_scenarios/catalogue.proposed.json`, junto a un recibo que vincula la selección de calidad y el resultado económico. Sus emisiones quedan desconocidas y el criterio ambiental desactivado. La activación operativa conserva esta base de estimación y sus límites, vincula las notas a los digests originales y transporta los intervalos descriptivos a la traza. En ausencia de emisiones, el perfil equilibrado fija calidad/coste en 0,5/0,5. El protocolo final y la evaluación P2/P3 siguen pendientes; la activación no convierte el consumo supuesto en medido. [Recibo verificable](../evidence/catalogue-activation.json).
