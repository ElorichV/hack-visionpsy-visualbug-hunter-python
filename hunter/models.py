from dataclasses import dataclass

BOX = tuple[float, float, float, float]
KINDS = {"overlap", "clipped_text", "offscreen_button", "low_contrast"}
VIEWPORTS = {"desktop": (1280, 800), "tablet": (768, 1024), "mobile": (390, 844)}
STATES = ("default", "checkout", "settings", "clean")


@dataclass(frozen=True)
class ElementCue:
    selector: str
    box: BOX
    text_clipped: bool = False
    contrast: float | None = None
    overlap_target: bool = False
    button: bool = False


@dataclass(frozen=True)
class CaptureContext:
    viewport: str
    state: str
    width: int
    height: int
    image: bytes
    mime_type: str
    cues: tuple[ElementCue, ...] = ()


@dataclass(frozen=True)
class BugFinding:
    kind: str
    selector: str
    description: str
    box: BOX


@dataclass(frozen=True)
class PlaywrightStep:
    description: str
    code: str


@dataclass(frozen=True)
class CaptureResult:
    context: CaptureContext
    findings: list[BugFinding]
    latency_ms: float


@dataclass(frozen=True)
class EvaluationMetrics:
    tp: int
    fp: int
    fn: int
    precision: float
    recall: float
    f1: float
    mean_latency_ms: float
    p95_latency_ms: float


@dataclass(frozen=True)
class ScanReport:
    adapter: str
    capture_mode: str
    captures: list[CaptureResult]
    metrics: EvaluationMetrics
