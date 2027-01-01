from collections.abc import Iterable
from math import ceil
from statistics import mean

from hunter.models import CaptureResult, EvaluationMetrics


def evaluate(captures: Iterable[CaptureResult], seeded: Iterable[dict[str, str]]) -> EvaluationMetrics:
    expected = {(row["viewport"], row["state"], row["kind"], row["selector"]) for row in seeded}
    tp = fp = 0
    latencies = []
    for capture in captures:
        latencies.append(capture.latency_ms)
        for finding in capture.findings:
            key = capture.context.viewport, capture.context.state, finding.kind, finding.selector
            if key in expected:
                expected.remove(key)
                tp += 1
            else:
                fp += 1
    fn = len(expected)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return EvaluationMetrics(
        tp, fp, fn, precision, recall, f1,
        mean(latencies) if latencies else 0.0,
        sorted(latencies)[ceil(0.95 * len(latencies)) - 1] if latencies else 0.0,
    )
