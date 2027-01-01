# Supuestos

- Alcance: prioridad 1 del [hub](https://github.com/ElorichV/hackathons-jan-2027-hub/blob/main/hackatones/05-visionpsy-2027.md), Computer Use. La tienda Northstar Supply y sus datos son ficticios.
- La matriz fija usa desktop (1280×800), tablet (768×1024) y móvil (390×844) en los estados `default`, `checkout`, `settings` y `clean`. No equivale a una auditoría general de accesibilidad ni de funcionalidad. El botón roto está parcialmente fuera del viewport, no tiene lógica de negocio real.
- Chromium usa 1 píxel del dispositivo por píxel CSS. Los rectángulos se expresan como `[x, y, ancho, alto]` desde la esquina superior izquierda de la captura.
- El modelo vive en el equipo del usuario. Se usa la distribución oficial GGUF de QVAC con `llama-server` b11938 en una interfaz loopback, sin servicio en la nube. La descarga inicial requiere red. Los pesos, resultados generados y configuración local no se versionan. El lanzador usa CPU por defecto; GPU requiere un binario compatible.
- CI no descarga ni ejecuta pesos. El mock con Chromium calcula reglas sobre geometría y estilo del DOM. El modo fixture usa geometría sintética y SVG, no renderiza la app. Ningún adaptador consulta el manifiesto; solo se usa para evaluar.
- El emparejamiento usa viewport, estado, tipo y selector exactos. Una detección duplicada cuenta como falso positivo; la calidad del rectángulo no interviene en la métrica. Si un denominador es cero, la métrica correspondiente es cero.
- El adaptador ignora y registra las filas del modelo que no cumplen el contrato (por ejemplo, un rectángulo de área cero). Una respuesta sin una lista de hallazgos válida detiene el escaneo.
- La latencia mide solo la llamada al adaptador (incluido el transporte local para VisionPsy); excluye el arranque del servidor, la captura y la escritura del reporte. El p95 es por rango más próximo.
- No se da por hecho que se haya enviado un BUIDL ni que la página del concurso esté publicada.
