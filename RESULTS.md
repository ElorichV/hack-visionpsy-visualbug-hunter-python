# Resultados

**VisionPsy2 850M, ejecutado localmente:** detectó 2 de 4 defectos sembrados en 12 capturas de Chromium. Reportó 11 falsos positivos (F1: 0,235). El mock recuperó los 4 sin falsos positivos. Su resultado valida las reglas y el pipeline de prueba, no el rendimiento del modelo.

## Entorno

Ubuntu 22.04.5 LTS x86_64, 4 vCPU Intel Xeon, 15 GiB de RAM, inferencia por CPU. Python 3.11.18, Playwright 1.66.1 y Chromium 161.0.8219.4. Modelo oficial QVAC VisionPsy2 850M `q4_k_m-imat` con proyector Q8, servido localmente por llama.cpp b11938 (19cce6919).

## Bugs sembrados y detectados

| Adaptador / captura | Sembrados | Detectados | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| VisionPsy2 850M / Chromium | 4 | 13 | 2 | 11 | 2 | 0,154 | 0,500 | 0,235 |
| Mock / Chromium | 4 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |
| Mock / fixture sintético | 4 | 4 | 4 | 0 | 0 | 1,000 | 1,000 | 1,000 |

| Escena | Sembrado | Resultado de VisionPsy |
|---|---|---|
| Desktop / default | Solapamiento de `#primary` | No detectado |
| Tablet / settings | Contraste bajo de `#details` | Detectado |
| Móvil / default | Texto cortado de `#product` | Detectado |
| Móvil / checkout | Botón `#primary` fuera del viewport | No detectado |

## Latencia por captura

Milisegundos por llamada al adaptador. La medición del modelo incluye el transporte loopback; ninguna columna incluye la captura, el arranque ni la escritura del reporte.

| Viewport | Estado | VisionPsy2 850M | Mock / Chromium |
|---|---|---:|---:|
| Desktop | default | 412,413 | 0,016 |
| Desktop | checkout | 3577,316 | 0,016 |
| Desktop | settings | 402,334 | 0,011 |
| Desktop | clean | 580,149 | 0,011 |
| Tablet | default | 3712,827 | 0,012 |
| Tablet | checkout | 3646,843 | 0,017 |
| Tablet | settings | 8054,823 | 0,019 |
| Tablet | clean | 21039,958 | 0,014 |
| Móvil | default | 25507,956 | 0,014 |
| Móvil | checkout | 22791,057 | 0,014 |
| Móvil | settings | 27997,595 | 0,010 |
| Móvil | clean | 27699,965 | 0,011 |
| | **Media** | **12118,603** | **0,014** |
| | **p95** | **27997,595** | **0,019** |

Mock sintético: media 0,006 ms, p95 0,025 ms. Las latencias describen una sola ejecución por modo y varían según la carga, el viewport, la caché del servidor y la longitud de la respuesta.

## Falsos positivos y límites

- Desktop/checkout: el modelo marcó el botón como fuera de pantalla aunque estaba visible. Tablet/clean: marcó el título como cortado aunque se veía completo.
- Móvil/clean: emitió hallazgos de recorte y contraste incluso cuando sus descripciones decían que no había un problema claro.
- Se ignoraron tres filas con cajas inválidas: tablet/settings, móvil/settings y móvil/clean. Hubo respuestas con rectángulos válidos sintácticamente pero demasiado grandes o fuera de la imagen; el emparejamiento no mide su precisión espacial. No se presentan las anotaciones como etiquetas humanas.
- La muestra es pequeña y de una sola app. El mock usa geometría y estilos del DOM (o mediciones sintéticas) y no hace inferencia visual. Sus cifras no predicen el rendimiento fuera de esta fixture.

## Reproducir

Instala el runtime, Chromium y ambos GGUF como indica [README.md](README.md). En una terminal:

```bash
VISIONPSY_MODEL_PATH="$PWD/artifacts/models/VisionPsy2-850M-q4_k_m-imat.gguf" \
VISIONPSY_DEVICE=cpu python -m hunter.visionpsy_server
```

En otra, desde el mismo entorno:

```bash
python -m hunter --adapter visionpsy --output artifacts/visionpsy
python -m hunter --adapter mock --capture playwright --output artifacts/mock-browser
python -m hunter --adapter mock --capture fixture --output artifacts/mock-fixture
python -m pytest -v
```

Cada carpeta de salida contiene `report.json`, `report.html` y las 12 capturas. Pytest: **27/27 pruebas pasaron**, incluida la captura real con Chromium y la ejecución de un paso de reproducción.
