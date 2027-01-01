import json

import pytest

from hunter.evaluator import evaluate
from hunter.models import BugFinding, CaptureContext, CaptureResult, EvaluationMetrics, ScanReport
from hunter.reporter import write_reports
from hunter.repro import playwright_step

CAPTURE = CaptureContext("mobile", "checkout", 390, 844, b"example", "image/png")
BUG = BugFinding("offscreen_button", "#primary", "<b>Cut-off action</b>", (420, 40, 44, 36))


def test_metrics_count_duplicates_and_wrong_capture_as_false_positives():
    capture = CaptureResult(CAPTURE, [BUG, BUG], 5.0)
    no_findings = CaptureResult(CaptureContext("tablet", "checkout", 768, 1024, b"", "image/png"), [], 1.0)
    manifest = [
        {"viewport": "mobile", "state": "checkout", "kind": "offscreen_button", "selector": "#primary"},
        {"viewport": "desktop", "state": "checkout", "kind": "offscreen_button", "selector": "#primary"},
    ]
    assert evaluate([capture, no_findings], manifest) == EvaluationMetrics(1, 1, 1, 0.5, 0.5, 0.5, 3.0, 5.0)


def test_empty_metrics():
    assert evaluate([], []) == EvaluationMetrics(0, 0, 0, 0, 0, 0, 0, 0)


def test_report_embeds_image_and_escapes_model_text(tmp_path):
    results = [CaptureResult(CAPTURE, [BUG], 0.2)]
    write_reports(ScanReport("adapter", "playwright", results, evaluate(results, [])), tmp_path)
    data = json.loads((tmp_path / "report.json").read_text())
    html = (tmp_path / "report.html").read_text()
    assert data["metrics"]["fp"] == 1
    assert data["captures"][0]["findings"][0]["reproduction"]["code"] == playwright_step(CAPTURE, BUG).code
    assert (tmp_path / "mobile-checkout.png").read_bytes() == CAPTURE.image
    assert "data:image/png;base64,ZXhhbXBsZQ==" in html
    assert '<rect x="388" y="40" width="2"' in html
    assert "&lt;b&gt;Cut-off action&lt;/b&gt;" in html


def test_reproduction_is_valid_python_with_escaped_selector():
    finding = BugFinding("overlap", "#foo'\n", "test", (1, 2, 3, 4))
    step = playwright_step(CAPTURE, finding)
    compile(step.code, "<playwright step>", "exec")
    assert 'browser.new_page(viewport={"width": 390, "height": 844})' in step.code
    assert '"/?state=checkout"' in step.code
    assert repr(finding.selector) in step.code


def test_output_cannot_be_a_file(tmp_path):
    output = tmp_path / "file"
    output.touch()
    with pytest.raises(FileExistsError):
        write_reports(ScanReport("mock", "fixture", [], evaluate([], [])), output)
