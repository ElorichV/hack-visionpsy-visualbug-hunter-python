import argparse
import sys
from pathlib import Path

from hunter.adapters.mock_adapter import DeterministicMockAdapter
from hunter.adapters.visionpsy_local import VisionPsyLocalAdapter
from hunter.runner import scan


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scan the Northstar Supply fixture for visual bugs.")
    parser.add_argument("--adapter", choices=("mock", "visionpsy"), default="mock")
    parser.add_argument("--capture", choices=("fixture", "playwright"))
    parser.add_argument("--chromium-executable", type=Path, help="Use a specific local Chromium binary.")
    parser.add_argument("--output", type=Path, default=Path("artifacts"))
    args = parser.parse_args(argv)
    capture_mode = args.capture or ("playwright" if args.adapter == "visionpsy" else "fixture")
    if args.adapter == "visionpsy" and capture_mode != "playwright":
        parser.error("the VisionPsy adapter requires --capture playwright")
    try:
        adapter = VisionPsyLocalAdapter() if args.adapter == "visionpsy" else DeterministicMockAdapter()
        report = scan(adapter, capture_mode, args.output, args.chromium_executable)
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"Scan failed: {exc}", file=sys.stderr)
        return 1
    m = report.metrics
    print(f"{report.adapter} / {report.capture_mode}: {len(report.captures)} captures")
    print(f"TP={m.tp} FP={m.fp} FN={m.fn} Precision={m.precision:.3f} Recall={m.recall:.3f} F1={m.f1:.3f}")
    print(f"Adapter latency: mean={m.mean_latency_ms:.3f} ms p95={m.p95_latency_ms:.3f} ms")
    print(f"Reports: {args.output / 'report.html'} and {args.output / 'report.json'}")
    return 0
