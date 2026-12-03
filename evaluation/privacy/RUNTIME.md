# Protección de entrada v4 y comprobación separada

La batería prospectiva v3 obtuvo 16 TP, 16 FN, 6 FP y 26 TN: sensibilidad 0,50. Sus 1536 aplicaciones correctas de política no corrigen esos falsos negativos. Treinta y dos posiciones de despacho correspondientes a contenido protegido, etiquetado público y autorizado llegaron al resolutor interceptado; no se enviaron a proveedores. Es una carencia del detector, no una prueba de fuga observada.

La aplicación incorpora `runtime_privacy.py` antes de seleccionar, ejecutar directamente o delegar al coordinador. La capa inspecciona una copia NFKC sin caracteres Unicode Cf, conserva el texto original y amplía señales de identificación, pagos, salud, credenciales, nacimiento, ubicación y categorías especiales. Una señal en texto declarado público eleva la etiqueta efectiva a sensible antes de invocar los servicios existentes. Una etiqueta restringida nunca se rebaja. La traza diferencia etiqueta declarada, efectiva, versión, hash y reglas sin guardar valores detectados. La inspección sigue siendo conservadora e incompleta; no certifica que un texto sin señal sea público.

No se modifica `privacy.py`, ni los servicios históricos, sus resultados o sus recibos. Las API añaden la capa v4; los comandos de los experimentos reproducen su v3 original. La aplicación del cambio se documenta como una versión posterior al núcleo, no como una corrección retrospectiva de su prueba.

`challenge-v1` se convierte en evidencia de desarrollo para v4 y se informa como tal. La batería nueva `fresh-v4.json` contiene 32 casos, dieciséis protegidos y dieciséis negativos, fijados después del código y antes de puntuar. Son sintéticos y creados con IA con exposición al código; no hay revisión humana, independencia externa o estimación representativa de exactitud. No se retocan reglas después de abrirla.

Se comprueban 768 posiciones de política en la API de selección (32 casos, tres etiquetas, dos autorizaciones y cuatro perfiles) y 384 posiciones de ejecución directa (mismos casos/etiquetas/autorizaciones y dos destinos). El resolutor se intercepta antes de claves o transporte. Los endpoints se ejercitan mediante ASGI en memoria y base temporal; no son una captura de paquetes. Se exige registrar la etiqueta efectiva y conservar todos los falsos positivos y negativos. El monitor de sockets no debe observar conexiones en estas rutas bloqueadas/interceptadas. La propagación al coordinador tiene pruebas unitarias separadas; no se atribuye una campaña LLM completa.

Se informa la comparación retrospectiva sobre desarrollo separada de la batería nueva. Cero falsos negativos, si se obtiene, solo corresponde a esos dieciséis positivos nuevos. La prueba contenida de transporte v3 mantiene su evidencia y su frontera: dos inferencias locales separadas del núcleo, receptor positivo en loopback y aislamiento del proceso hijo de Ollama. No se generaliza a todo el Mac o a las API remotas reales.

```sh
.venv/bin/python -m evaluation.privacy.runtime_check prepare
# Publicar el recibo antes de puntuar.
/usr/bin/sandbox-exec -f evaluation/privacy/local-only.sb \
  .venv/bin/python -m evaluation.privacy.runtime_check run
```
