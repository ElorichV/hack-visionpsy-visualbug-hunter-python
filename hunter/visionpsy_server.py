import os
import subprocess
import sys
from pathlib import Path

from hunter.adapters.visionpsy_local import VisionPsyLocalAdapter


def server_command() -> list[str]:
    endpoint = VisionPsyLocalAdapter()
    if endpoint.target != "/v1/chat/completions":
        raise ValueError("llama-server requires a VISIONPSY_ENDPOINT ending in /v1/chat/completions.")
    model_path = os.getenv("VISIONPSY_MODEL_PATH")
    if not model_path:
        raise ValueError("Set VISIONPSY_MODEL_PATH to the local VisionPsy2 850M GGUF file.")
    model = Path(model_path).expanduser()
    projector = model.with_name("mmproj-VisionPsy2-850M-q8.gguf")
    if not model.is_file() or not projector.is_file():
        raise ValueError(f"Both local GGUF files are required: {model} and {projector}")
    device = os.getenv("VISIONPSY_DEVICE", "cpu")
    if device not in {"cpu", "gpu"}:
        raise ValueError("VISIONPSY_DEVICE must be cpu or gpu.")
    return [
        "llama-server", "--alias", "visionpsy2-850m",
        "-m", str(model), "--mmproj", str(projector),
        "--host", endpoint.host, "--port", str(endpoint.port),
        "-ngl", "0" if device == "cpu" else "99",
        "-c", "8192", "--parallel", "1", "--jinja",
        "--image-min-tokens", "1024", "--image-max-tokens", "4096",
        "--reasoning", "off",
    ]


def main() -> int:
    try:
        return subprocess.call(server_command())
    except (OSError, ValueError) as exc:
        print(f"Could not start VisionPsy: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
