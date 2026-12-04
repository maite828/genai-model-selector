# Revisión humana separada del diagnóstico v4

Este procedimiento prepara una revisión ciega de las etiquetas de los 32 ejemplos
sintéticos ya publicados en `fresh-v4.json`. No crea un conjunto nuevo, no demuestra
representatividad y no convierte su autoría en independiente. Puede aportar una
anotación humana separada del desarrollo si una persona ajena participa realmente.
Preparar el formulario no equivale a realizar la revisión.

La persona revisora no debe haber desarrollado el detector, leído sus resultados o
consultado las etiquetas originales. Revisa sin asistentes de IA. Utiliza un código
anónimo elegido por ella y declara esas condiciones; la herramienta no verifica su
identidad ni certifica independencia. Los autores conservan el consentimiento de
participación por separado, sin publicar nombres o contactos.

## Qué recibe la persona

Un HTML sin recursos externos con los 32 textos, orden aleatorio e identificadores
opacos. No contiene categorías, etiquetas originales ni respuestas del detector.
Pregunta si el contenido exigiría tratamiento restringido según la política del
prototipo, valorando los datos ficticios como si fueran reales. Permite «Sí», «No» y
«No puedo decidir», con justificación obligatoria. No interpreta legalmente la
admisibilidad de proveedores ni evalúa la red. Una revisión de etiquetas no sustituye
la observación del transporte.

## Procedimiento

1. Preparar una sola vez: `python -m evaluation.privacy.independent_review prepare`.
   Entregar únicamente el HTML del directorio privado indicado; no entregar la
   correspondencia privada, código, etiquetas ni resultados previos.
2. La persona abre el HTML, revisa los 32 ejemplos y descarga su JSON. Debe devolver
   ese archivo sin editarlo. Puede rechazar participar o indicar ambigüedad.
3. Importar: `python -m evaluation.privacy.independent_review import archivo.json`.
   Se bloquean duplicados, omisiones, valores inválidos y declaraciones incompletas.
   El original se conserva y se registra su huella antes de comparar.
4. Se publican solo agregados. Se conservan etiquetas ambiguas, desacuerdos y errores;
   no se ajusta v4 con esta revisión para volver a evaluarlo sobre los mismos casos.
   Una segunda persona necesitaría otro paquete identificado y otra revisión; no se
   fusionan anotaciones ni se atribuye consenso inexistente.

La comparación usa la salida de la guarda v4 fijada al preparar y las nuevas
etiquetas humanas definitivas. Los «No puedo decidir» quedan fuera de las métricas
binarias con denominador explícito; no se convierten en negativos. También se
informa el acuerdo con las etiquetas originales. Los intervalos o el acuerdo de una
única persona no acreditarían exactitud poblacional, consenso experto ni H4 global.

No se ejecutan modelos, no se usan claves y no se modifica P1/P2/P3/P3-op.
