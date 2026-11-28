# Comparación de candidatos locales

Este protocolo compara cinco generadores ya instalados con diez casos sintéticos de desarrollo, dos por familia. No modifica los generadores activos, el analizador ni el catálogo. Cada modelo realiza un calentamiento separado y los mismos diez casos de generación directa. Se fijan las versiones, las opciones y los criterios antes de inferir: temperatura 0, semilla 42, contexto 4.096 y salida máxima 512; JSON cuando el enunciado lo pide. La versión de Ollama y el digest se comprueban durante la captura.

```sh
.venv/bin/python evaluation/audit/ollama_inventory.py --hash-weights --models llama3.2:latest qwen2.5:latest gemma3:latest mistral:latest llama3.1:latest
.venv/bin/python evaluation/selection/compare_local.py --inventory data/audit/INVENTORY --execute
.venv/bin/python evaluation/selection/checks.py data/selection/RUN
.venv/bin/python -m unittest discover -s evaluation/selection -q
```

El inventario contrasta el tag actual del registro. Un indicador de coincidencia falso puede reflejar un tag cambiado, no corrupción: se investiga sin sobrescribir el modelo. En el corte actual, Gemma utiliza un manifiesto local anterior, cuya huella y todas las capas se verificaron; la consulta del manifiesto antiguo al registro devolvió 404. El controlador requiere esa prueba local separada en `gemma3.local_integrity.json`. No permite utilizar un modelo no verificado por una simple omisión de la comprobación.

Los seis casos de prueba por función se congelan en el plan y se ejecutan solo en Docker, sin red, montajes o credenciales y con límites. Se admiten anotaciones seguras de tipos incorporados; la fuente ejecutada no se reescribe. Una construcción no soportada queda sin comprobar, no se convierte en un cero funcional. Los resultados de formato se separan de la corrección del código. La revisión de textos conserva la rúbrica de cuatro dimensiones y se identifica como propuesta IA, sin validación humana ni cegamiento.

## Corte del 28 de noviembre de 2026

| Modelo | Q propuesta por IA | Mediana de solicitud (s) | JSON de referencia correcto | Pruebas de código |
| --- | ---: | ---: | ---: | ---: |
| Gemma 3 local | 0,753 | 2,90 | 1/4 | 10/12 |
| Llama 3.1 | 0,733 | 3,02 | 0/4 | 10/12 |
| Qwen 2.5 | 0,722 | 3,51 | 1/4 | 10/12 |
| Llama 3.2 | 0,627 | 1,30 | 0/4 | 10/12 |
| Mistral | 0,615 | 4,38 | 0/4 | 3/12 |

Los cinco completaron 10/10 respuestas; cinco calentamientos adicionales se conservaron sin puntuarlos. Q no es porcentaje de acierto ni probabilidad calibrada. Los diez casos y la revisión IA solo permiten priorizar candidatos para caracterización; las diferencias de criterio documentadas son suficientes para que cambien algunas puntuaciones. Excluir el caso de licencia potencialmente ambiguo mantiene el orden de las medias, sin probar superioridad.

Ningún modelo resolvió por completo los dos casos de razonamiento. Las cinco versiones de eliminación de duplicados fallaron pruebas funcionales. Se propone Gemma para ampliar caracterización y Llama 3.2 como referencia compacta, manteniendo Qwen como control. Antes de adoptar Gemma debe resolverse la disponibilidad reproducible de la versión concreta. La ausencia de soporte nativo de herramientas en su ficha no la excluye como generador; el analizador es un rol diferente que esta prueba no evaluó.

La mediana se calcula después del calentamiento e incluye las comprobaciones del script, sin analizador, selector o interfaz. Los tiempos no prueban eficiencia energética: no se midió energía ni coste eléctrico. Se conservaron 50 respuestas medidas, cinco calentamientos y los fallos, con 43/60 pruebas funcionales de código superadas. Las 156 pruebas locales del software/verificadores pasan; esto es una medida distinta de la calidad del código generado.

Evidencia resumida: `evaluation/evidence/local-model-comparison.json`. Fichas exploratorias: `evaluation/selection/model-cards.json`; no son el catálogo operativo. Respuestas, planes completos y revisiones: `data/selection`, excluido de Git. Veinte propuestas IA se reutilizaron solo tras igualdad byte a byte con respuestas anteriores, sin aportar independencia. Las fichas humanas originales siguen sin modificaciones.
