# Cierre integral del TFM

Plan de 28/11/2026 para la entrega del 07/12/2026. Fuente: memoria v3, SHA-256 `a865e6ae8f8117f8bbe5910d308656e3daef43c1a916e5729eb75a2245617eb4`. El [registro de cierre](plan.json) relaciona los compromisos con evidencia, carencias y condiciones de aceptación. No certifica que estén terminados.

## Alcance y orden

1. Fijar dos modelos reproducibles, versiones, política de generación y rúbrica. Completar 100 casos de caracterización P1, preparar 25 de ajuste P2 y sellar 75 de prueba P3, separados por grupos semánticos. Las referencias no se envían al generador.
2. Ejecutar 200 respuestas P1 y 50 P2. Registrar comprobaciones objetivas, procedencia de las valoraciones, fallos y ausencias. Consolidar el catálogo y congelar normalización y perfil antes de P3.
3. En paralelo, corregir y validar privacidad, comprobar el analizador con herramientas, fallos operativos, interfaz, fidelidad de trazas, cobertura y reproducción. Las 156 pruebas actuales no sustituyen estas comprobaciones pendientes.
4. Congelar WSM, B1 y B2 con idénticas restricciones. Ejecutar 150 respuestas P3 y 30 ejecuciones operativas sobre diez solicitudes preseleccionadas. Conservar todos los resultados, también los desfavorables.
5. Analizar diferencias emparejadas, cobertura, abstención y sensibilidad; actualizar implementación, evaluación y conclusiones de la memoria, anexos y referencias. Revisar la presentación UNIR y asociar la entrega a un commit y sus pruebas.

El total previsto es **430 inferencias**, todavía no ejecutadas como experimento final. Los pilotos de desarrollo no se presentan como prueba final. El siguiente entregable es el paquete revisable de datos, referencias, rúbrica y particiones; una tabla de huecos previstos no equivale a ese paquete.

## Condiciones para cerrar

- Solo hay sensor CPU/GPU/ANE: no mide toda la electricidad del Mac. Precio de compra y tarifa no bastan para un coste completo. Documentar supuestos y fronteras; los desconocidos no valen cero. H1/H2 requieren evidencia compatible o se declaran no evaluables con justificación.
- La memoria contempla un perfil calidad–coste si no se valida el criterio ambiental; cualquier elección se fija antes de P3, conservando la limitación y la evaluación ambiental disponible.
- Las revisiones asistidas por IA no son revisiones personales de Maite o Arturo ni votos humanos independientes. Los autores deben revisar realmente las valoraciones y confirmar sus contribuciones.
- Groq permanece exploratorio con presupuesto de 0 € y límites existentes. SUS es opcional; AHP/TOPSIS y autonomía avanzada son extensiones según la memoria vigente. No se suprimen compromisos obligatorios para ajustar resultados o fechas.
- La memoria v3 sigue siendo el Word vigente. Este plan y los informes posteriores preparan su actualización; no significan que el documento ya incorpore los resultados finales.

## Calendario objetivo, condicionado a las dependencias

| Fechas | Entregable |
| --- | --- |
| 28–30 noviembre | Materiales y particiones, configuración fijada, P1 y revisión |
| 1–2 diciembre | P2, catálogo, comparadores y condiciones de evaluación congelados |
| 3–4 diciembre | P3 y submuestra operativa |
| 5–6 diciembre | Análisis, memoria completa y comprobación visual |
| 7 diciembre | Revisión de autores y paquete trazable de entrega |

El calendario es una previsión, no evidencia de ejecución. Si una dependencia no se cumple, registrar el incumplimiento y su efecto; no abrir P3 para ganar tiempo ni fabricar una conclusión favorable.
