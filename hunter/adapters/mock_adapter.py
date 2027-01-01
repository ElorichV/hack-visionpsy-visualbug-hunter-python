from hunter.models import BOX, BugFinding, CaptureContext


def intersection(a: BOX, b: BOX) -> BOX | None:
    left, top = max(a[0], b[0]), max(a[1], b[1])
    right, bottom = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    return (left, top, right - left, bottom - top) if right > left and bottom > top else None


class DeterministicMockAdapter:
    def detect(self, capture: CaptureContext) -> list[BugFinding]:
        findings = []
        for cue in capture.cues:
            x, y, w, h = cue.box
            outside = x < 0 or y < 0 or x + w > capture.width or y + h > capture.height
            if cue.button and outside:
                findings.append(BugFinding("offscreen_button", cue.selector, "Button crosses the viewport.", cue.box))
            if cue.text_clipped:
                findings.append(BugFinding("clipped_text", cue.selector, "Text overflows its clipped container.", cue.box))
            if cue.contrast is not None and cue.contrast < 4.5:
                findings.append(BugFinding("low_contrast", cue.selector, "Text contrast is below 4.5:1.", cue.box))
            if cue.button and cue.overlap_target:
                for other in capture.cues:
                    if other.button or not other.overlap_target:
                        continue
                    overlap = intersection(cue.box, other.box)
                    if overlap:
                        findings.append(BugFinding("overlap", cue.selector, f"Button covers {other.selector}.", overlap))
                        break
        return findings
