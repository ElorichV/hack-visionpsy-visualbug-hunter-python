# VisualBug Hunter

VisualBug Hunter recorre una tienda ficticia con Playwright y busca defectos que aparecen solo en ciertos tamaños de pantalla. Funciona con **QVAC VisionPsy2 850M ejecutado localmente** o con un **mock determinista** para CI. El reporte HTML abre sin servidor e incluye capturas anotadas y código Playwright para reproducir los hallazgos.

## Inicio rápido

Requiere Python 3.11 o posterior. Para ejecutar un escaneo sin Chromium ni pesos:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install '.[test,browser]'
python -m hunter --adapter mock --capture fixture --output artifacts/mock-fixture
```

Abre `artifacts/mock-fixture/report.html`. Esta ruta usa capturas SVG simuladas. Para probar el DOM y generar capturas reales:

```bash
python -m playwright install chromium
python -m pytest -v
python -m hunter --adapter mock --capture playwright --output artifacts/mock-browser
```

En Linux, si faltan bibliotecas de Chromium, usa `python -m playwright install --with-deps chromium`. `--chromium-executable /ruta/a/chromium` permite seleccionar un binario local. `--output` elige la carpeta del reporte HTML/JSON y las capturas.

## VisionPsy2 850M local

1. Instala `llama-server` de [llama.cpp b11938](https://github.com/ggml-org/llama.cpp/releases/tag/b11938) y agrégalo al `PATH`. Es la versión que usa el [código de referencia de QVAC](https://github.com/tether-ai-research/qvac-visionpsy2/tree/main/llama-cpp-inference).
2. Descarga ambos archivos de [QVAC VisionPsy2 850M GGUF](https://huggingface.co/qvac/VisionPsy2-850M-GGUF) en la misma carpeta. Por ejemplo, con el CLI de Hugging Face:

   ```bash
   hf download qvac/VisionPsy2-850M-GGUF \
     VisionPsy2-850M-q4_k_m-imat.gguf mmproj-VisionPsy2-850M-q8.gguf \
     --local-dir artifacts/models
   ```

3. En una terminal, arranca el servidor local. `.env.example` enumera las variables; el programa lee el entorno, no carga un archivo `.env` automáticamente.

   ```bash
   export VISIONPSY_MODEL_PATH="$PWD/artifacts/models/VisionPsy2-850M-q4_k_m-imat.gguf"
   export VISIONPSY_DEVICE=cpu
   python -m hunter.visionpsy_server
   ```

4. En otra terminal con el mismo entorno virtual, después de que el servidor indique que está listo:

   ```bash
   python -m hunter --adapter visionpsy --output artifacts/visionpsy
   ```

`VISIONPSY_ENDPOINT` se puede configurar en ambas terminales (por defecto, `http://127.0.0.1:8765/v1/chat/completions`). El adaptador acepta solo HTTP loopback y no sigue redirecciones. El servidor no requiere credenciales y debe usarse en un equipo de confianza. Deténlo con Ctrl+C al terminar. El modo VisionPsy requiere capturas PNG de Chromium y no hace fallback al mock si el servidor falla.

## Reproducir un hallazgo

Levanta la tienda con `python -m http.server --bind 127.0.0.1 --directory app 8000`. En una tarjeta del reporte, expande **Playwright reproduction**, copia el bloque en `repro.py` y ejecuta `python repro.py`. El script abre el estado al tamaño correspondiente, guarda `repro.png` y muestra el rectángulo del selector. Usa `DEMO_URL` si levantas la tienda en otro puerto.

## Flujo

1. `app/` cambia de estado por navegación y de layout por viewport. La matriz cubre 12 escenas, con cuatro defectos sembrados.
2. `hunter/capture.py` obtiene la imagen y mediciones del DOM. Solo el mock usa esas mediciones; VisionPsy recibe la imagen y las instrucciones del detector.
3. `hunter/evaluator.py` compara los hallazgos con el manifiesto una vez terminado el escaneo.
4. `hunter/reporter.py` genera HTML autocontenido, JSON y capturas individuales.

[Resultados](RESULTS.md) · [Supuestos](ASSUMPTIONS.md) · [Guion de demo](SUBMISSION.md) · [Licencia MIT](LICENSE)
