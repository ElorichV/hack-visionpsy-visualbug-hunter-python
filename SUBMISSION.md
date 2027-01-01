# VisualBug Hunter — Computer Use

**Propuesta para DoraHacks:** VisualBug Hunter recorre una tienda ficticia en tres tamaños de pantalla. Playwright captura cuatro estados y QVAC VisionPsy2 850M evalúa las capturas en el mismo equipo. Cada hallazgo incluye imagen anotada, selector y código Playwright para reproducirlo. Un adaptador determinista verifica la infraestructura en CI sin descargar el modelo.

**Cómo evaluarlo:** consulta [RESULTS.md](RESULTS.md) para ver precision, recall y F1 de cada adaptador y los errores del modelo; [README.md](README.md) incluye los comandos para reproducirlos.

## Guion de demo — 1 min 50 s

**Antes de grabar:** instala Chromium y los pesos, arranca el servidor del modelo y genera ambos reportes. Arranca también la tienda en el puerto 8000 y deja lista una reproducción copiada del reporte. El escaneo completo por CPU puede durar varios minutos: en la demo se muestra la ejecución pregrabada, no se promete que dure 2 minutos.

| Tiempo | Acción y narración |
|---|---|
| 0:00–0:15 | Abre la tienda en desktop y móvil. «El mismo flujo puede romperse solo en un viewport. En esta tienda sembramos cuatro defectos y dejamos escenas limpias». |
| 0:15–0:35 | Muestra el arranque local y el comando `python -m hunter --adapter visionpsy`. «Playwright toma 12 capturas y VisionPsy2 850M las evalúa por loopback. No se envían a una API externa». |
| 0:35–1:00 | Abre el reporte ya generado. «Cada cuadro corresponde a la ubicación estimada por el adaptador. No damos por correcto un hallazgo solo porque tiene una anotación». |
| 1:00–1:25 | Cambia al reporte mock con Chromium y abre el checkout móvil. Expande «Playwright reproduction», ejecuta el paso y muestra `repro.png` con el botón cortado. |
| 1:25–1:50 | Abre `RESULTS.md` y compara ambas filas. «El mock mide si el pipeline recupera los defectos sembrados; los resultados del modelo se reportan por separado, con sus aciertos y errores». |
