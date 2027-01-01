import json
from contextlib import contextmanager, nullcontext
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from time import perf_counter

from hunter.adapters.base import VisionAdapter
from hunter.capture import fixture_captures, playwright_captures
from hunter.evaluator import evaluate
from hunter.models import CaptureResult, ScanReport
from hunter.reporter import write_reports

APP = Path(__file__).resolve().parent.parent / "app"


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


@contextmanager
def serve_app():
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(_QuietHandler, directory=str(APP))) as server:
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            thread.join()


def scan(
    adapter: VisionAdapter, capture_mode: str, output: Path, chromium_executable: Path | None = None,
) -> ScanReport:
    if capture_mode not in {"fixture", "playwright"}:
        raise ValueError(f"Unknown capture mode: {capture_mode}")
    with serve_app() if capture_mode == "playwright" else nullcontext() as base_url:
        source = (
            playwright_captures(base_url, chromium_executable)
            if capture_mode == "playwright"
            else nullcontext(fixture_captures())
        )
        with source as captures:
            results = []
            for context in captures:
                start = perf_counter()
                findings = adapter.detect(context)
                results.append(CaptureResult(context, findings, (perf_counter() - start) * 1000))
    seeded = json.loads((APP / "seeded_bugs.json").read_text(encoding="utf-8"))
    report = ScanReport(type(adapter).__name__, capture_mode, results, evaluate(results, seeded))
    write_reports(report, output)
    return report
