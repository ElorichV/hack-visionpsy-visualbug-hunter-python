from typing import Protocol

from hunter.models import BugFinding, CaptureContext


class VisionAdapter(Protocol):
    def detect(self, capture: CaptureContext) -> list[BugFinding]: ...
