import json
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest

from hunter.adapters.mock_adapter import DeterministicMockAdapter, intersection
from hunter.adapters.visionpsy_local import VisionPsyError, VisionPsyLocalAdapter
from hunter.models import BugFinding, CaptureContext, ElementCue

PNG = CaptureContext("mobile", "checkout", 390, 844, b"png", "image/png")


@contextmanager
def endpoint(status, body):
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            requests.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            self.send_response(status)
            if status == 302:
                self.send_header("Location", "https://example.invalid")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/v1/chat/completions", requests
        finally:
            server.shutdown()
            thread.join()


def completion(findings):
    return json.dumps({"choices": [{"message": {"content": json.dumps({"findings": findings})}}]}).encode()


def test_mock_detects_from_cues_without_using_fixture_identity():
    screenshot = CaptureContext("mobile", "clean", 400, 600, b"", "image/svg+xml", (
        ElementCue("#headline", (8, 8, 16, 20), text_clipped=True, contrast=1.5, overlap_target=True),
        ElementCue("#pay", (12, 15, 400, 20), overlap_target=True, button=True),
    ))
    observed = DeterministicMockAdapter().detect(screenshot)
    assert {finding.kind for finding in observed} == {"offscreen_button", "clipped_text", "low_contrast", "overlap"}
    assert observed[-1].box == (12, 15, 12, 13)
    assert DeterministicMockAdapter().detect(PNG) == []
    assert intersection((1, 1, 2, 2), (3, 1, 2, 2)) is None


@pytest.mark.parametrize("rows", [[], [
    {"kind": "offscreen_button", "selector": "#primary", "description": "Cut-off action", "box": [363, 445, 100, 40]},
]])
def test_visionpsy_posts_png_and_parses_findings(rows, monkeypatch):
    with endpoint(200, completion(rows)) as (url, requests):
        monkeypatch.setenv("VISIONPSY_ENDPOINT", url)
        findings = VisionPsyLocalAdapter().detect(PNG)
    assert findings == [BugFinding(row["kind"], row["selector"], row["description"], tuple(row["box"])) for row in rows]
    path, payload = requests[0]
    assert path == "/v1/chat/completions"
    assert payload["model"] == "visionpsy2-850m"
    assert payload["messages"][0]["content"][0]["image_url"]["url"] == "data:image/png;base64,cG5n"
    assert "390 by 844" in payload["messages"][0]["content"][1]["text"]


@pytest.mark.parametrize("url", [
    "https://127.0.0.1", "http://localhost.example", "http://user@localhost", "http://127.0.0.1/#fragment",
])
def test_visionpsy_rejects_nonlocal_endpoint(url):
    with pytest.raises(ValueError, match="loopback"):
        VisionPsyLocalAdapter(url)


@pytest.mark.parametrize(("status", "body", "message"), [
    (302, b"", "HTTP 302"),
    (500, b"", "HTTP 500"),
    (200, b"invalid JSON", "Invalid findings JSON"),
    (200, b'{"choices":[]}', "Invalid findings JSON"),
    (200, completion({}), "Invalid findings JSON"),
    pytest.param(200, b" " * 1_048_577, "exceeded 1 MiB", id="oversized"),
])
def test_visionpsy_reports_bad_responses(status, body, message):
    with endpoint(status, body) as (url, _), pytest.raises(VisionPsyError, match=message):
        VisionPsyLocalAdapter(url).detect(PNG)


def test_visionpsy_rejects_synthetic_images():
    context = CaptureContext("mobile", "clean", 390, 844, b"svg", "image/svg+xml")
    with pytest.raises(VisionPsyError, match="real PNG"):
        VisionPsyLocalAdapter().detect(context)


def test_visionpsy_keeps_valid_findings_when_model_returns_degenerate_box(caplog):
    invalid = {"kind": "offscreen_button", "selector": "#primary", "description": "Not detected", "box": [0, 0, 0, 0]}
    valid = {"kind": "low_contrast", "selector": "#details", "description": "Low contrast", "box": [1, 2, 80, 20]}
    with endpoint(200, completion([invalid, valid])) as (url, _):
        assert VisionPsyLocalAdapter(url).detect(PNG) == [
            BugFinding("low_contrast", "#details", "Low contrast", (1, 2, 80, 20)),
        ]
    assert "Ignoring invalid VisionPsy finding 1 for mobile/checkout." in caplog.text
