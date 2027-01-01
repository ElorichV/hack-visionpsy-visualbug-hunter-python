import json
import subprocess
import sys
from pathlib import Path

import pytest

from hunter.adapters.mock_adapter import DeterministicMockAdapter
from hunter.cli import main
from hunter.runner import scan, serve_app
from hunter.visionpsy_server import server_command


def test_cli_scan_fixture(tmp_path):
    process = subprocess.run(
        [sys.executable, "-m", "hunter", "--output", str(tmp_path)], capture_output=True, text=True, check=True,
    )
    assert "TP=4 FP=0 FN=0 Precision=1.000 Recall=1.000 F1=1.000" in process.stdout
    report = json.loads((tmp_path / "report.json").read_text())
    assert report["capture_mode"] == "fixture"
    assert len(report["captures"]) == 12
    assert all(not capture["findings"] for capture in report["captures"] if capture["state"] == "clean")
    assert "No findings." in (tmp_path / "report.html").read_text()


def test_cli_rejects_synthetic_capture_for_live_model(tmp_path, capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--adapter", "visionpsy", "--capture", "fixture", "--output", str(tmp_path)])
    assert exc.value.code == 2
    assert "requires --capture playwright" in capsys.readouterr().err


def test_cli_reports_output_error(tmp_path, capsys):
    output = tmp_path / "not-a-directory"
    output.touch()
    assert main(["--output", str(output)]) == 1
    assert "Scan failed:" in capsys.readouterr().err


def test_runner_rejects_unknown_capture_mode(tmp_path):
    with pytest.raises(ValueError, match="Unknown capture mode"):
        scan(DeterministicMockAdapter(), "invalid", tmp_path)


def test_browser_scan_and_reproduction(tmp_path, monkeypatch):
    api = pytest.importorskip("playwright.sync_api")
    report = scan(DeterministicMockAdapter(), "playwright", tmp_path)
    assert (report.metrics.tp, report.metrics.fp, report.metrics.fn) == (4, 0, 0)
    assert (tmp_path / "desktop-default.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    data = json.loads((tmp_path / "report.json").read_text())
    mobile = next(row for row in data["captures"] if (row["viewport"], row["state"]) == ("mobile", "checkout"))
    code = mobile["findings"][0]["reproduction"]["code"]
    monkeypatch.chdir(tmp_path)
    with serve_app() as url:
        monkeypatch.setenv("DEMO_URL", url)
        exec(compile(code, "<playwright step>", "exec"), {})
        with api.sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 390, "height": 844})
            page.goto(f"{url}/?state=clean")
            page.get_by_role("button", name="Continue").click()
            assert page.get_by_role("status").inner_text() == "Preview action completed."
            browser.close()
    assert Path("repro.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_local_server_command_uses_environment(tmp_path, monkeypatch):
    model = tmp_path / "model.gguf"
    model.touch()
    projector = tmp_path / "mmproj-VisionPsy2-850M-q8.gguf"
    projector.touch()
    monkeypatch.setenv("VISIONPSY_MODEL_PATH", str(model))
    monkeypatch.setenv("VISIONPSY_DEVICE", "gpu")
    monkeypatch.setenv("VISIONPSY_ENDPOINT", "http://localhost:8234/v1/chat/completions")
    command = server_command()
    assert command[command.index("-m") + 1] == str(model)
    assert command[command.index("--mmproj") + 1] == str(projector)
    assert command[command.index("--host") + 1] == "127.0.0.1"
    assert command[command.index("--port") + 1] == "8234"
    assert command[command.index("-ngl") + 1] == "99"


def test_local_server_requires_model_path(monkeypatch):
    monkeypatch.delenv("VISIONPSY_MODEL_PATH", raising=False)
    monkeypatch.delenv("VISIONPSY_ENDPOINT", raising=False)
    with pytest.raises(ValueError, match="Set VISIONPSY_MODEL_PATH"):
        server_command()
