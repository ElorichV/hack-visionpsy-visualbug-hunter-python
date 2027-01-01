import base64
import http.client
import json
import logging
import math
import os
from urllib.parse import urlsplit

from hunter.models import KINDS, BugFinding, CaptureContext

LOGGER = logging.getLogger(__name__)
DEFAULT_ENDPOINT = "http://127.0.0.1:8765/v1/chat/completions"
FINDINGS_SCHEMA = {
    "type": "object",
    "properties": {
        "findings": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "kind": {"enum": sorted(KINDS)},
                    "selector": {"type": "string"},
                    "description": {"type": "string"},
                    "box": {
                        "type": "array", "items": {"type": "number"},
                        "minItems": 4, "maxItems": 4,
                    },
                },
                "required": ["kind", "selector", "description", "box"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["findings"],
    "additionalProperties": False,
}


class VisionPsyError(RuntimeError):
    pass


class VisionPsyLocalAdapter:
    def __init__(self, endpoint: str | None = None):
        url = urlsplit(endpoint if endpoint is not None else os.getenv("VISIONPSY_ENDPOINT", DEFAULT_ENDPOINT))
        if (url.scheme != "http" or url.hostname not in {"localhost", "127.0.0.1", "::1"}
                or url.username is not None or url.password is not None or url.fragment):
            raise ValueError("VISIONPSY_ENDPOINT must be a loopback HTTP URL with no credentials or fragment.")
        self.host = "127.0.0.1" if url.hostname == "localhost" else url.hostname
        self.port = url.port if url.port is not None else 80
        self.target = url.path or "/"
        if url.query:
            self.target += "?" + url.query

    def detect(self, capture: CaptureContext) -> list[BugFinding]:
        if capture.mime_type != "image/png":
            raise VisionPsyError("VisionPsy requires a real PNG screenshot. Use --capture playwright.")
        prompt = (
            f"Inspect this {capture.width} by {capture.height} CSS pixel storefront screenshot. "
            "Find unintended overlap, clipped_text, offscreen_button, or low_contrast. "
            "Use #primary for the Continue button, #product for the product heading, "
            "and #details for the sentence beginning Includes. Do not assume a defect without evidence. "
            "Give at most one finding per kind and selector, with a short description and a "
            "box [x, y, width, height] in CSS pixels from the top left. An offscreen button's box may "
            "extend beyond the viewport. Return an empty findings array if there are no defects."
        )
        image = base64.b64encode(capture.image).decode("ascii")
        payload = {
            "model": "visionpsy2-850m",
            "temperature": 0,
            "max_tokens": 512,
            "response_format": {"type": "json_object", "schema": FINDINGS_SCHEMA},
            "messages": [{"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{image}"}},
                {"type": "text", "text": prompt},
            ]}],
        }
        connection = http.client.HTTPConnection(self.host, self.port, timeout=120)
        try:
            connection.request("POST", self.target, json.dumps(payload), {"Content-Type": "application/json"})
            response = connection.getresponse()
            if response.status != 200:
                raise VisionPsyError(f"Local VisionPsy bridge returned HTTP {response.status}.")
            body = response.read(1_048_577)
        except (OSError, http.client.HTTPException) as exc:
            raise VisionPsyError(f"Could not reach the local VisionPsy bridge: {exc}") from exc
        finally:
            connection.close()
        if len(body) > 1_048_576:
            raise VisionPsyError("Local VisionPsy response exceeded 1 MiB.")
        try:
            completion = json.loads(body)["choices"][0]
            rows = json.loads(completion["message"]["content"])["findings"]
            if not isinstance(rows, list):
                raise ValueError
        except (LookupError, TypeError, ValueError, OverflowError) as exc:
            raise VisionPsyError("Invalid findings JSON from the local VisionPsy bridge.") from exc
        findings = []
        for index, row in enumerate(rows, start=1):
            try:
                findings.append(_parse_finding(row))
            except (LookupError, TypeError, ValueError, OverflowError):
                LOGGER.warning(
                    "Ignoring invalid VisionPsy finding %d for %s/%s.", index, capture.viewport, capture.state,
                )
        return findings


def _parse_finding(row: dict) -> BugFinding:
    kind, selector, description, box = (row[key] for key in ("kind", "selector", "description", "box"))
    if (kind not in KINDS or not isinstance(selector, str) or not selector.strip()
            or not isinstance(description, str) or not description.strip()
            or not isinstance(box, list) or len(box) != 4
            or any(type(value) not in (int, float) or not math.isfinite(value) for value in box)
            or box[2] <= 0 or box[3] <= 0):
        raise ValueError
    return BugFinding(kind, selector, description, tuple(box))
