import base64
import json
from dataclasses import asdict
from html import escape
from pathlib import Path

from hunter.models import BugFinding, CaptureContext, ScanReport
from hunter.repro import playwright_step


def write_reports(report: ScanReport, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    sections = []
    for result in report.captures:
        context = result.context
        key = f"{context.viewport}-{context.state}"
        extension = "png" if context.mime_type == "image/png" else "svg"
        filename = f"{key}.{extension}"
        (output / filename).write_bytes(context.image)
        findings = [
            asdict(finding) | {"reproduction": asdict(playwright_step(context, finding))}
            for finding in result.findings
        ]
        rows.append({
            "viewport": context.viewport, "state": context.state, "width": context.width,
            "height": context.height, "image": filename, "latency_ms": result.latency_ms, "findings": findings,
        })
        sections.append(_capture_section(context, result.findings, result.latency_ms))
    summary = {"adapter": report.adapter, "capture_mode": report.capture_mode, "metrics": asdict(report.metrics)}
    (output / "report.json").write_text(json.dumps(summary | {"captures": rows}, indent=2) + "\n", encoding="utf-8")
    (output / "report.html").write_text(_document(report, sections), encoding="utf-8")


def _capture_section(ctx: CaptureContext, findings: list[BugFinding], latency: float) -> str:
    data = base64.b64encode(ctx.image).decode("ascii")
    boxes = []
    cards = []
    for i, finding in enumerate(findings, start=1):
        x, y, w, h = finding.box
        left, top = min(max(x, 0), ctx.width - 2), min(max(y, 0), ctx.height - 2)
        right = min(max(x + w, left + 2), ctx.width)
        bottom = min(max(y + h, top + 2), ctx.height)
        boxes.append(
            f'<rect x="{left}" y="{top}" width="{right - left}" height="{bottom - top}"/>'
            f'<text x="{max(4, min(left, ctx.width - 28))}" y="{max(22, top)}">{i}</text>'
        )
        step = playwright_step(ctx, finding)
        cards.append(
            f"<article><h3>{i}. {escape(finding.kind)} · {escape(finding.selector)}</h3>"
            f"<p>{escape(finding.description)}</p>"
            f"<p>Box (x, y, width, height): <code>{escape(str(finding.box))}</code></p>"
            f"<details><summary>Playwright reproduction</summary><p>{escape(step.description)}</p>"
            f"<pre>{escape(step.code)}</pre></details></article>"
        )
    image = (
        f'<div class="capture"><img src="data:{escape(ctx.mime_type)};base64,{data}"'
        f' width="{ctx.width}" height="{ctx.height}" alt="{escape(ctx.state)} storefront on {escape(ctx.viewport)}">'
        f'<svg aria-hidden="true" viewBox="0 0 {ctx.width} {ctx.height}">{"".join(boxes)}</svg></div>'
    )
    return (
        f"<section><h2>{escape(ctx.viewport)} / {escape(ctx.state)}</h2>"
        f"<p>{len(findings)} findings · {latency:.3f} ms adapter latency</p>{image}"
        f'{"".join(cards) if cards else "<p>No findings.</p>"}</section>'
    )


def _document(report: ScanReport, sections: list[str]) -> str:
    m = report.metrics
    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>VisualBug Hunter report</title>
<style>
body {{ margin: 2rem auto; padding: 0 1rem; max-width: 70rem; background: #f0f5f2; color: #163832; font: 1rem/1.5 system-ui, sans-serif; }}
section, article {{ margin: 1rem 0; padding: 1rem; background: white; border: 1px solid #b4cec6; border-radius: .6rem; }}
h1, h2, h3 {{ margin: .25rem 0; }}
.capture {{ position: relative; width: fit-content; max-width: 100%; }}
img {{ display: block; max-width: 100%; height: auto; }}
svg {{ position: absolute; inset: 0; width: 100%; height: 100%; }}
rect {{ fill: none; stroke: #b71229; stroke-width: 3; }}
text {{ font: bold 24px system-ui; fill: #b71229; stroke: white; stroke-width: 4; paint-order: stroke; }}
pre {{ overflow: auto; padding: .75rem; background: #f0f5f2; }}
summary {{ cursor: pointer; }}
</style>
<main><h1>VisualBug Hunter report</h1>
<p>{escape(report.adapter)} adapter · {escape(report.capture_mode)} capture · {len(report.captures)} captures</p>
<p>TP {m.tp} · FP {m.fp} · FN {m.fn} · Precision {m.precision:.1%} · Recall {m.recall:.1%} · F1 {m.f1:.1%}</p>
<p>Adapter latency: mean {m.mean_latency_ms:.3f} ms · p95 {m.p95_latency_ms:.3f} ms</p>
<p>Boxes outside the screenshot are marked at its nearest edge; finding cards retain the original coordinates.</p>
{"".join(sections)}
</main></html>
"""
