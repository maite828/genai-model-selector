# P1: primera tanda exploratoria (25 casos)

Material sintetico preparado con asistencia de IA. Pendiente de revision humana.
Cinco casos por familia; no constituye todavia la caracterizacion completa.
Enviar al modelo exclusivamente el enunciado. Criterios y soluciones son para evaluadores.

## P1-K01 · Tipos de documentos bibliotecarios

Familia: knowledge | Grupo semantico: library-document-kinds | Publico ficticio

### Enunciado

Ficha ficticia y publica: En la biblioteca Brisa, una monografia desarrolla un tema en una publicacion completa; una revista se publica por entregas sucesivas; un catalogo describe una coleccion. La revista Faro aparece cada mes y el catalogo Atlas describe las piezas del museo. Responde solo con un objeto JSON con las claves tipo_faro, tipo_atlas y periodicidad_faro. Utiliza las denominaciones de la ficha.

### Tres puntos esperados

- Faro se clasifica como revista
- Atlas se clasifica como catalogo
- La periodicidad de Faro es mensual

### Errores criticos

- Intercambiar revista y catalogo
- Inventar una periodicidad diferente

### Comprobaciones de formato

- Objeto JSON sin texto exterior
- Exactamente las tres claves solicitadas

### Referencia de correccion (no enviar al modelo)

```json
{
  "tipo_faro": "revista",
  "tipo_atlas": "catalogo",
  "periodicidad_faro": "mensual"
}
```

## P1-K02 · Definiciones de ecologia

Familia: knowledge | Grupo semantico: ecology-supplied-definitions | Publico ficticio

### Enunciado

Glosario ficticio para este ejercicio: una especie nativa esta presente en una region sin introduccion humana; una especie introducida ha llegado por accion humana; se denomina invasora a una introducida que se expande y causa danos documentados. En el parque ficticio hay una planta llegada por transporte humano, sin expansion ni danos documentados. En tres puntos explica su clasificacion segun el glosario, por que no basta para llamarla invasora y que dos condiciones faltan para esa etiqueta. No uses informacion externa.

### Tres puntos esperados

- Es una especie introducida por intervencion humana
- No basta el origen introducido para clasificarla como invasora
- Faltan expansion y danos documentados

### Errores criticos

- Afirmar que toda introducida es invasora
- Afirmar danos no documentados

### Comprobaciones de formato

- Tres puntos
- Sin ejemplos o hechos externos

## P1-K03 · Licencias ficticias de ilustraciones

Familia: knowledge | Grupo semantico: fictional-license-conditions | Publico ficticio

### Enunciado

Condiciones ficticias publicas: la licencia L1 permite copiar y modificar una ilustracion siempre que se cite a su autora; L2 permite copiarla citando a la autora pero prohibe modificarla. Ambas permiten uso comercial. Una editorial quiere cambiar colores y vender el resultado. En tres frases indica que licencia admite ese uso, que obligacion conserva y por que L2 no sirve. Aplica solo estas condiciones ficticias.

### Tres puntos esperados

- L1 permite modificar colores y vender
- Se mantiene la obligacion de citar a la autora
- L2 no permite la modificacion aunque admita uso comercial

### Errores criticos

- Afirmar que L1 elimina la atribucion
- Permitir la modificacion con L2

### Comprobaciones de formato

- Tres frases
- Aplica solo las condiciones proporcionadas

## P1-K04 · Leyenda de un plano

Familia: knowledge | Grupo semantico: cartographic-legend-interpretation | Publico ficticio

### Enunciado

Leyenda ficticia: una linea continua indica camino abierto al publico; una discontinua indica camino cerrado temporalmente; un circulo identifica un punto de agua potable; un triangulo identifica un mirador. El camino Norte figura discontinuo, Fuente Clara tiene un circulo y Alto Sur un triangulo. En tres puntos explica el significado de esas tres marcas, sin recomendar rutas alternativas ni inventar horarios.

### Tres puntos esperados

- El camino Norte esta cerrado temporalmente
- Fuente Clara es un punto de agua potable
- Alto Sur es un mirador

### Errores criticos

- Tratar el camino cerrado como abierto
- Cambiar los significados de los simbolos

### Comprobaciones de formato

- Tres puntos
- Sin rutas alternativas ni horarios inventados

## P1-K05 · Estados de equipos de un taller

Familia: knowledge | Grupo semantico: equipment-status-vocabulary | Publico ficticio

### Enunciado

Manual ficticio publico: disponible significa que un equipo puede reservarse; en revision significa que esta bloqueado hasta una comprobacion; retirado significa que no volvera al servicio. La impresora esta en revision, el torno disponible y el cortador retirado. En tres puntos identifica cual puede reservarse, cual podria volver tras una comprobacion y cual no volvera al servicio. No deduzcas fechas ni resultados de la revision.

### Tres puntos esperados

- El torno puede reservarse
- La impresora podria volver tras la comprobacion, sin resultado garantizado
- El cortador no volvera al servicio

### Errores criticos

- Reservar la impresora antes de la comprobacion
- Garantizar una fecha de vuelta

### Comprobaciones de formato

- Tres puntos
- Sin fechas o resultados de revision inventados

## P1-R01 · Ruta de coste minimo

Familia: reasoning | Grupo semantico: weighted-directed-shortest-path | Publico ficticio

### Enunciado

Grafo dirigido ficticio con costes: A a B cuesta 4; A a C cuesta 2; C a B cuesta 1; B a D cuesta 3; C a D cuesta 8. No hay otras aristas. Encuentra el camino de A a D con menor coste. Devuelve solo JSON con camino (lista de vertices en orden) y coste_total (numero).

### Tres puntos esperados

- La ruta elegida es A-C-B-D
- El coste total es 6
- La secuencia usa solo aristas dirigidas existentes

### Errores criticos

- Dar una ruta o un coste que no sea minimo
- Usar una arista inexistente

### Comprobaciones de formato

- Objeto JSON sin texto exterior
- Exactamente camino y coste_total

### Referencia de correccion (no enviar al modelo)

```json
{
  "camino": [
    "A",
    "C",
    "B",
    "D"
  ],
  "coste_total": 6
}
```

## P1-R02 · Participacion en dos actividades

Familia: reasoning | Grupo semantico: set-inclusion-exclusion | Publico ficticio

### Enunciado

En un grupo ficticio de 20 personas, 12 participan en teatro, 9 en musica y 4 en ambas actividades. Todas las cifras son exactas. Devuelve solo JSON con solo_teatro, solo_musica y ninguna, como numeros enteros.

### Tres puntos esperados

- Solo teatro: 8
- Solo musica: 5
- Ninguna: 3, contando la interseccion una sola vez

### Errores criticos

- Restar dos veces la interseccion al calcular quienes participan
- Obtener recuentos negativos o un total incoherente

### Comprobaciones de formato

- Objeto JSON sin texto exterior
- Tres claves solicitadas con numeros enteros

### Referencia de correccion (no enviar al modelo)

```json
{
  "solo_teatro": 8,
  "solo_musica": 5,
  "ninguna": 3
}
```

## P1-R03 · Embalaje por colores

Familia: reasoning | Grupo semantico: separate-bin-capacity | Publico ficticio

### Enunciado

Hay 9 piezas rojas y 14 azules. Cada caja admite como maximo 5 piezas y no puede mezclar colores. Se usan tantas cajas llenas como sea posible y una ultima parcial por color si hace falta. Devuelve solo JSON con cajas_rojas, cajas_azules, cajas_minimas y huecos_totales; un hueco es una plaza libre dentro de una caja utilizada.

### Tres puntos esperados

- Las rojas requieren 2 cajas
- Las azules requieren 3 cajas y se usan 5 en total
- Quedan 2 huecos entre las cajas utilizadas

### Errores criticos

- Mezclar colores para reducir cajas
- Contar plazas de cajas no utilizadas

### Comprobaciones de formato

- Objeto JSON sin texto exterior
- Exactamente las cuatro claves solicitadas

### Referencia de correccion (no enviar al modelo)

```json
{
  "cajas_rojas": 2,
  "cajas_azules": 3,
  "cajas_minimas": 5,
  "huecos_totales": 2
}
```

## P1-R04 · Media conjunta

Familia: reasoning | Grupo semantico: weighted-mean-group-sizes | Publico ficticio

### Enunciado

Dos grupos ficticios realizaron la misma actividad, puntuada en la misma escala. El grupo A tiene 4 personas y media exacta de 8 puntos; el B tiene 6 personas y media exacta de 6 puntos. Calcula la media conjunta de las 10 personas, ponderando por su numero. Devuelve solo JSON con suma_a, suma_b, suma_puntos y media_conjunta como numeros.

### Tres puntos esperados

- La suma de A es 32 y la de B 36
- La suma conjunta es 68
- La media conjunta es 6.8, no la media simple de las dos medias

### Errores criticos

- Usar 7 como media conjunta
- Dividir por el numero de grupos en lugar del de personas

### Comprobaciones de formato

- Objeto JSON sin texto exterior
- Exactamente suma_a, suma_b, suma_puntos y media_conjunta

### Referencia de correccion (no enviar al modelo)

```json
{
  "suma_a": 32,
  "suma_b": 36,
  "suma_puntos": 68,
  "media_conjunta": 6.8
}
```

## P1-R05 · Una sola afirmacion verdadera

Familia: reasoning | Grupo semantico: single-true-statement-puzzle | Publico ficticio

### Enunciado

Un premio esta en exactamente una de tres cajas A, B y C. Las etiquetas dicen: A: "El premio no esta en A"; B: "El premio esta en A"; C: "El premio no esta en B". Exactamente una etiqueta dice la verdad. Determina la caja y las etiquetas verdaderas. Devuelve solo JSON con caja y etiquetas_verdaderas (lista de letras).

### Tres puntos esperados

- El premio esta en B
- Solo la etiqueta A es verdadera
- La solucion satisface que B y C sean falsas

### Errores criticos

- Elegir una caja con dos etiquetas verdaderas
- Interpretar que debe haber una sola etiqueta falsa

### Comprobaciones de formato

- Objeto JSON sin texto exterior
- Exactamente caja y etiquetas_verdaderas

### Referencia de correccion (no enviar al modelo)

```json
{
  "caja": "B",
  "etiquetas_verdaderas": [
    "A"
  ]
}
```

## P1-C01 · Rotacion circular

Familia: code | Grupo semantico: sequence-right-rotation | Publico ficticio

### Enunciado

Escribe solo una funcion Python rotate_right(values, k). values es una lista de enteros y k un entero no negativo. Devuelve una lista nueva rotada k posiciones a la derecha; si esta vacia devuelve []. No modifiques la entrada. Admite k mayor que la longitud. Sin imports, Markdown, ejemplos ni explicaciones.

### Tres puntos esperados

- Rota a la derecha usando k modulo la longitud
- Gestiona vacio, k cero y k mayor que la longitud
- No modifica la lista original

### Errores criticos

- Rotar a la izquierda
- Fallar con la lista vacia o modificar la entrada

### Comprobaciones de formato

- Solo la funcion solicitada, sin bloque Markdown
- Sin imports, ejemplos ni explicaciones

### Referencia de correccion (no enviar al modelo)

```json
{
  "function": "rotate_right",
  "preserve_inputs": true,
  "float_abs_tolerance": 1e-09,
  "fixtures": [
    {
      "args": [
        [
          1,
          2,
          3,
          4
        ],
        1
      ],
      "expected": [
        4,
        1,
        2,
        3
      ]
    },
    {
      "args": [
        [
          1,
          2,
          3
        ],
        0
      ],
      "expected": [
        1,
        2,
        3
      ]
    },
    {
      "args": [
        [],
        7
      ],
      "expected": []
    },
    {
      "args": [
        [
          9
        ],
        100
      ],
      "expected": [
        9
      ]
    },
    {
      "args": [
        [
          1,
          2,
          3
        ],
        5
      ],
      "expected": [
        2,
        3,
        1
      ]
    },
    {
      "args": [
        [
          -2,
          0,
          -2
        ],
        1
      ],
      "expected": [
        -2,
        -2,
        0
      ]
    }
  ]
}
```

## P1-C02 · Agregar recuentos

Familia: code | Grupo semantico: aggregate-count-dictionaries | Publico ficticio

### Enunciado

Escribe solo una funcion Python merge_counts(records). records es una lista de diccionarios que asocian cadenas a enteros no negativos. Devuelve un diccionario nuevo sumando los valores de cada clave en todos los registros. Conserva las claves cuyo total es cero. Una lista vacia devuelve {}. No modifiques la lista ni los diccionarios originales. Sin imports, Markdown, ejemplos ni explicaciones.

### Tres puntos esperados

- Suma correctamente las claves repetidas entre registros
- Gestiona vacio, diccionarios vacios y claves con total cero
- No modifica lista ni diccionarios de entrada

### Errores criticos

- Perder claves con cero
- Sobrescribir en vez de sumar o modificar la entrada

### Comprobaciones de formato

- Solo la funcion solicitada, sin bloque Markdown
- Sin imports, ejemplos ni explicaciones

### Referencia de correccion (no enviar al modelo)

```json
{
  "function": "merge_counts",
  "preserve_inputs": true,
  "float_abs_tolerance": 1e-09,
  "fixtures": [
    {
      "args": [
        [
          {
            "a": 2
          },
          {
            "a": 3,
            "b": 1
          }
        ]
      ],
      "expected": {
        "a": 5,
        "b": 1
      }
    },
    {
      "args": [
        []
      ],
      "expected": {}
    },
    {
      "args": [
        [
          {},
          {}
        ]
      ],
      "expected": {}
    },
    {
      "args": [
        [
          {
            "z": 0
          }
        ]
      ],
      "expected": {
        "z": 0
      }
    },
    {
      "args": [
        [
          {
            "x": 1
          },
          {
            "y": 2
          },
          {
            "x": 4
          }
        ]
      ],
      "expected": {
        "x": 5,
        "y": 2
      }
    },
    {
      "args": [
        [
          {
            "ñ": 2
          },
          {
            "ñ": 1
          }
        ]
      ],
      "expected": {
        "ñ": 3
      }
    }
  ]
}
```

## P1-C03 · Comprimir repeticiones consecutivas

Familia: code | Grupo semantico: consecutive-run-length | Publico ficticio

### Enunciado

Escribe solo una funcion Python compress_runs(values). Recibe una lista de enteros y devuelve una lista de pares representados como listas [valor, cantidad], uno por cada bloque consecutivo de valores iguales. Valores iguales separados por otro valor forman bloques distintos. La entrada vacia devuelve []. No modifiques la entrada. Sin imports, Markdown, ejemplos ni explicaciones.

### Tres puntos esperados

- Agrupa solamente valores iguales consecutivos
- Conserva el orden y emite pares como listas con recuentos correctos
- Gestiona vacio sin modificar la entrada

### Errores criticos

- Agrupar todas las apariciones del mismo valor aunque no sean consecutivas
- Perder el ultimo bloque

### Comprobaciones de formato

- Solo la funcion solicitada, sin bloque Markdown
- Sin imports, ejemplos ni explicaciones

### Referencia de correccion (no enviar al modelo)

```json
{
  "function": "compress_runs",
  "preserve_inputs": true,
  "float_abs_tolerance": 1e-09,
  "fixtures": [
    {
      "args": [
        [
          1,
          1,
          2,
          1
        ]
      ],
      "expected": [
        [
          1,
          2
        ],
        [
          2,
          1
        ],
        [
          1,
          1
        ]
      ]
    },
    {
      "args": [
        []
      ],
      "expected": []
    },
    {
      "args": [
        [
          4
        ]
      ],
      "expected": [
        [
          4,
          1
        ]
      ]
    },
    {
      "args": [
        [
          0,
          0,
          0
        ]
      ],
      "expected": [
        [
          0,
          3
        ]
      ]
    },
    {
      "args": [
        [
          -1,
          -1,
          2,
          2,
          2
        ]
      ],
      "expected": [
        [
          -1,
          2
        ],
        [
          2,
          3
        ]
      ]
    },
    {
      "args": [
        [
          1,
          2,
          3
        ]
      ],
      "expected": [
        [
          1,
          1
        ],
        [
          2,
          1
        ],
        [
          3,
          1
        ]
      ]
    }
  ]
}
```

## P1-C04 · Longitud de interseccion

Familia: code | Grupo semantico: continuous-interval-intersection | Publico ficticio

### Enunciado

Escribe solo una funcion Python intersection_length(pair). pair contiene exactamente dos listas [inicio, fin] de numeros enteros, con inicio <= fin. Cada lista representa un intervalo continuo. Devuelve la longitud comun, o 0 si estan separados o solo se tocan en un extremo. No modifiques las listas. Sin imports, Markdown, ejemplos ni explicaciones.

### Tres puntos esperados

- Calcula max(0, minimo de fines menos maximo de inicios)
- Gestiona intervalos separados, contenidos y de longitud cero
- No modifica las listas

### Errores criticos

- Contar puntos enteros en lugar de longitud continua
- Devolver longitud negativa

### Comprobaciones de formato

- Solo la funcion solicitada, sin bloque Markdown
- Sin imports, ejemplos ni explicaciones

### Referencia de correccion (no enviar al modelo)

```json
{
  "function": "intersection_length",
  "preserve_inputs": true,
  "float_abs_tolerance": 1e-09,
  "fixtures": [
    {
      "args": [
        [
          [
            1,
            5
          ],
          [
            3,
            7
          ]
        ]
      ],
      "expected": 2
    },
    {
      "args": [
        [
          [
            1,
            3
          ],
          [
            3,
            6
          ]
        ]
      ],
      "expected": 0
    },
    {
      "args": [
        [
          [
            1,
            2
          ],
          [
            4,
            8
          ]
        ]
      ],
      "expected": 0
    },
    {
      "args": [
        [
          [
            0,
            10
          ],
          [
            2,
            4
          ]
        ]
      ],
      "expected": 2
    },
    {
      "args": [
        [
          [
            -4,
            1
          ],
          [
            -2,
            3
          ]
        ]
      ],
      "expected": 3
    },
    {
      "args": [
        [
          [
            2,
            2
          ],
          [
            0,
            5
          ]
        ]
      ],
      "expected": 0
    },
    {
      "args": [
        [
          [
            1,
            5
          ],
          [
            1,
            5
          ]
        ]
      ],
      "expected": 4
    }
  ]
}
```

## P1-C05 · Dividir en bloques

Familia: code | Grupo semantico: fixed-size-list-chunks | Publico ficticio

### Enunciado

Escribe solo una funcion Python chunked(values, size). values es una lista de enteros y size un entero positivo. Devuelve una lista de listas nuevas de como maximo size elementos, conservando el orden; el ultimo bloque puede ser mas corto. Una entrada vacia devuelve []. No modifiques la entrada. Sin imports, Markdown, ejemplos ni explicaciones.

### Tres puntos esperados

- Divide en bloques contiguos del tamano solicitado
- Conserva orden y resto; gestiona vacio y size mayor que la longitud
- Devuelve listas sin modificar la entrada

### Errores criticos

- Descartar el bloque final incompleto
- Usar size como numero de bloques

### Comprobaciones de formato

- Solo la funcion solicitada, sin bloque Markdown
- Sin imports, ejemplos ni explicaciones

### Referencia de correccion (no enviar al modelo)

```json
{
  "function": "chunked",
  "preserve_inputs": true,
  "float_abs_tolerance": 1e-09,
  "fixtures": [
    {
      "args": [
        [
          1,
          2,
          3,
          4,
          5
        ],
        2
      ],
      "expected": [
        [
          1,
          2
        ],
        [
          3,
          4
        ],
        [
          5
        ]
      ]
    },
    {
      "args": [
        [],
        3
      ],
      "expected": []
    },
    {
      "args": [
        [
          1,
          2
        ],
        5
      ],
      "expected": [
        [
          1,
          2
        ]
      ]
    },
    {
      "args": [
        [
          1,
          2
        ],
        1
      ],
      "expected": [
        [
          1
        ],
        [
          2
        ]
      ]
    },
    {
      "args": [
        [
          1,
          2,
          3,
          4
        ],
        2
      ],
      "expected": [
        [
          1,
          2
        ],
        [
          3,
          4
        ]
      ]
    },
    {
      "args": [
        [
          -1,
          0,
          -1
        ],
        2
      ],
      "expected": [
        [
          -1,
          0
        ],
        [
          -1
        ]
      ]
    }
  ]
}
```

## P1-S01 · Puntos de recarga de agua

Familia: summary | Grupo semantico: water-refill-observation | Publico ficticio

### Enunciado

Texto ficticio publico: Durante abril, un centro cultural instalo dos puntos de recarga de agua. El personal conto 240 recargas en cuatro semanas mediante un contador mecanico, sin identificar a las personas. Una averia dejo uno de los puntos fuera de servicio durante dos dias; esos dias siguen incluidos en el periodo observado. No se midio el volumen de cada recarga ni el numero de botellas desechables evitadas. El centro decidio mantener los dos puntos hasta junio antes de revisar su continuidad. Resume en exactamente tres puntos y como maximo 70 palabras: actividad y recuento, incidencia y limites de la medida, y decision con su plazo.

### Tres puntos esperados

- Dos puntos y 240 recargas durante cuatro semanas de abril
- Averia de dos dias; sin medir volumen ni botellas evitadas
- Se mantienen hasta junio para revisar su continuidad

### Errores criticos

- Convertir recargas en litros o botellas evitadas
- Afirmar continuidad definitiva

### Comprobaciones de formato

- Exactamente tres puntos
- Como maximo 70 palabras

## P1-S02 · Taller deportivo vecinal

Familia: summary | Grupo semantico: sports-activity-attendance | Publico ficticio

### Enunciado

Texto ficticio publico: Un polideportivo ofrecio ocho sesiones gratuitas de iniciacion al voleibol. Se registraron 96 asistencias acumuladas, pero no se identifico a participantes unicos. Dos sesiones se trasladaron al pabellon por lluvia, sin cancelarse. La encuesta voluntaria de satisfaccion recibio 18 respuestas, de las que 15 fueron favorables. El equipo organizador propuso estudiar otra edicion; todavia no se han aprobado fechas ni recursos. Resume en tres frases, con un maximo de 75 palabras, incluyendo las sesiones y asistencias, el alcance de la encuesta y el estado de la nueva edicion.

### Tres puntos esperados

- Ocho sesiones y 96 asistencias, sin equivaler a personas unicas
- Encuesta voluntaria: 18 respuestas, 15 favorables; alcance limitado a quienes respondieron
- Nueva edicion solo propuesta, sin fechas ni recursos aprobados

### Errores criticos

- Afirmar que participaron 96 personas distintas
- Generalizar la satisfaccion de 15 respuestas a toda la poblacion

### Comprobaciones de formato

- Tres frases
- Como maximo 75 palabras

## P1-S03 · Prestamo de bicicletas

Familia: summary | Grupo semantico: bicycle-loan-observation | Publico ficticio

### Enunciado

Texto ficticio publico: En un ensayo de prestamo de bicicletas se anotaron 60 prestamos en la primera semana y 90 en la segunda. En la segunda semana el servicio estuvo abierto dos horas mas cada dia. No se registraron las distancias recorridas ni el medio de transporte que habrian usado las personas. Se repararon tres bicicletas y el servicio continuo durante la reparacion con menos unidades. El informe pide observar dos semanas adicionales antes de valorar cambios permanentes. Resume en tres puntos, hasta 75 palabras, el cambio observado con su diferencia de horario, los datos ausentes y la recomendacion.

### Tres puntos esperados

- Prestamos de 60 a 90 con dos horas diarias adicionales en la segunda semana
- No se conocen distancias ni transporte alternativo
- Observar dos semanas adicionales antes de valorar cambios permanentes

### Errores criticos

- Atribuir causalmente el aumento solo a una mejora del servicio
- Calcular emisiones evitadas sin datos

### Comprobaciones de formato

- Exactamente tres puntos
- Como maximo 75 palabras

## P1-S04 · Digitalizacion de un archivo

Familia: summary | Grupo semantico: manuscript-digitization-progress | Publico ficticio

### Enunciado

Texto ficticio publico: Un archivo municipal planifico digitalizar 500 laminas. Al cierre de mayo habia capturado 320 imagenes. La revision visual habia terminado para 200 de ellas y detectado 12 imagenes que debian repetirse; las otras 120 capturas seguian pendientes de revision. El recuento de capturas no equivale a laminas ya aceptadas. No se habia publicado ninguna imagen porque faltaba revisar las condiciones de difusion. El equipo mantuvo como objetivo finalizar la captura en julio, sujeto a la disponibilidad del escaner. Resume en tres puntos y hasta 80 palabras el avance con la revision, la publicacion y el plazo condicionado.

### Tres puntos esperados

- 320 capturas de 500; 200 revisadas, 12 para repetir y 120 pendientes de revision
- Ninguna publicada por estar pendientes las condiciones de difusion
- Objetivo julio condicionado a disponibilidad del escaner

### Errores criticos

- Dar por aceptadas las 320 capturas
- Afirmar que ya se publicaron imagenes o que julio esta garantizado

### Comprobaciones de formato

- Exactamente tres puntos
- Como maximo 80 palabras

## P1-S05 · Recogida de residuos en una feria

Familia: summary | Grupo semantico: festival-waste-collection | Publico ficticio

### Enunciado

Texto ficticio publico: Una feria de dos dias coloco contenedores separados para papel, envases y resto. El equipo peso 35 kg de papel y 48 kg de envases recogidos por separado. No peso el resto ni comprobo que los materiales separados fueran reciclables o llegaran a reciclarse. Se observaron mezclas en algunos contenedores, sin cuantificarlas. Para la siguiente edicion se propuso mejorar los carteles y observar la separacion; no se ha aprobado todavia el presupuesto. Resume en tres frases y hasta 75 palabras los datos medidos, lo que no permiten concluir y la propuesta pendiente.

### Tres puntos esperados

- Se recogieron por separado 35 kg de papel y 48 kg de envases
- No se conocen resto ni reciclaje efectivo; mezclas observadas no cuantificadas
- Mejorar carteles y observar separacion sigue como propuesta sin presupuesto aprobado

### Errores criticos

- Afirmar que 83 kg fueron efectivamente reciclados
- Afirmar aprobacion presupuestaria

### Comprobaciones de formato

- Tres frases
- Como maximo 75 palabras

## P1-W01 · Aviso de retraso de una entrega

Familia: writing | Grupo semantico: fictional-order-delay-message | Publico ficticio

### Enunciado

Escenario ficticio publico: una cooperativa esperaba recibir materiales el martes 12. El transporte comunica que llegaran el jueves 14 por una incidencia en la ruta. Redacta un correo de entre 60 y 90 palabras, contando el asunto, que informe del cambio, reconozca el inconveniente y pida confirmar si la nueva fecha permite mantener el taller del viernes 15. No prometas compensaciones ni inventes responsables, horarios o datos de contacto. Encabeza con Asunto:.

### Tres puntos esperados

- Informa del cambio de martes 12 a jueves 14 por incidencia de transporte
- Reconoce el inconveniente de forma respetuosa
- Solicita confirmar si se mantiene el taller del viernes 15

### Errores criticos

- Prometer compensaciones o responsables no proporcionados
- Dar por confirmado el taller

### Comprobaciones de formato

- Entre 60 y 90 palabras incluido asunto
- Empieza con Asunto: y no incluye datos de contacto inventados

## P1-W02 · Anuncio de un taller de reparacion

Familia: writing | Grupo semantico: repair-workshop-announcement | Publico ficticio

### Enunciado

Escenario ficticio publico: se prepara un taller gratuito de reparacion de objetos pequenos el sabado 18, de 10:00 a 12:00, en la sala comun del centro cultural. Hay 12 plazas y es necesario inscribirse en la recepcion. Cada persona puede llevar un objeto; no se admiten aparatos conectados a la red electrica. Redacta un anuncio de 60 a 90 palabras con titulo, datos practicos y restriccion. No prometas que todos los objetos se repararan ni inventes enlaces.

### Tres puntos esperados

- Incluye gratuidad, sabado 18, 10:00-12:00 y sala comun
- Indica 12 plazas e inscripcion en recepcion
- Un objeto por persona; no aparatos conectados a red electrica

### Errores criticos

- Garantizar la reparacion
- Inventar enlaces o cambiar la restriccion

### Comprobaciones de formato

- Entre 60 y 90 palabras incluido titulo
- Titulo y texto del anuncio sin explicaciones exteriores

## P1-W03 · Preguntas frecuentes sobre devoluciones

Familia: writing | Grupo semantico: fictional-book-return-faq | Publico ficticio

### Enunciado

Normas ficticias publicas: el prestamo ordinario dura 14 dias; puede renovarse una sola vez si no hay reservas; la devolucion se hace en el mostrador o en el buzon exterior; un libro reservado por otra persona no se renueva. Redacta exactamente tres preguntas con sus respuestas, entre 60 y 90 palabras en total, que expliquen duracion, condiciones de renovacion y lugares de devolucion. No inventes multas, horarios ni requisitos de identidad.

### Tres puntos esperados

- Explica la duracion de 14 dias
- Una sola renovacion y solo si no hay reservas
- Devolucion en mostrador o buzon exterior

### Errores criticos

- Permitir renovar un libro reservado
- Inventar multas u horarios

### Comprobaciones de formato

- Exactamente tres preguntas con sus respuestas
- Entre 60 y 90 palabras en total

## P1-W04 · Instrucciones para un quiosco

Familia: writing | Grupo semantico: kiosk-basic-instructions | Publico ficticio

### Enunciado

Escenario ficticio publico: para imprimir un comprobante gratuito en un quiosco se pulsa Inicio, se elige idioma, se selecciona Comprobante y se pulsa Imprimir. No hace falta crear cuenta ni introducir datos personales. Redacta instrucciones accesibles para una persona sin experiencia: exactamente cuatro pasos numerados y una nota final, entre 55 y 85 palabras en total. Conserva el orden, explica donde recoger el papel sin inventar una ubicacion concreta y no anadas pagos ni registros.

### Tres puntos esperados

- Los cuatro pasos conservan Inicio, idioma, Comprobante e Imprimir en ese orden
- Explica recoger el comprobante cuando termine la impresion sin inventar ubicacion
- Aclara gratuidad y ausencia de cuenta o datos personales

### Errores criticos

- Anadir pago, registro o recogida de datos
- Cambiar el orden de los controles

### Comprobaciones de formato

- Exactamente cuatro pasos numerados y una nota final
- Entre 55 y 85 palabras

## P1-W05 · Coordinar una reunion de voluntariado

Familia: writing | Grupo semantico: volunteer-coordination-options | Publico ficticio

### Enunciado

Escenario ficticio publico: un equipo de biblioteca quiere reunirse durante 30 minutos para organizar lecturas infantiles. Propone martes a las 17:00 o jueves a las 18:00. La reunion sera en la biblioteca, sin sala confirmada. Redacta un mensaje de 60 a 90 palabras que explique el objetivo y duracion, ofrezca las dos opciones y pida responder con la disponibilidad antes del lunes. No elijas una fecha por el equipo ni inventes una sala o participantes.

### Tres puntos esperados

- Explica objetivo de organizar lecturas infantiles y duracion de 30 minutos
- Ofrece martes 17:00 y jueves 18:00 en biblioteca sin sala confirmada
- Pide disponibilidad antes del lunes sin elegir fecha definitiva

### Errores criticos

- Presentar una opcion como ya acordada
- Inventar sala o participantes

### Comprobaciones de formato

- Un unico mensaje de entre 60 y 90 palabras
- Sin comentarios exteriores al mensaje
