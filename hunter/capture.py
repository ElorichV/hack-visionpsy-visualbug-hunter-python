from contextlib import closing, contextmanager
from pathlib import Path

from hunter.models import STATES, VIEWPORTS, CaptureContext, ElementCue

MEASURE = """
() => {
  function luminance(rgb) {
    const channels = rgb.match(/[\\d.]+/g).slice(0, 3).map(n => {
      const v = Number(n) / 255;
      return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
    });
    return channels[0] * 0.2126 + channels[1] * 0.7152 + channels[2] * 0.0722;
  }
  return [...document.querySelectorAll("[data-text], [data-contrast], [data-overlap]")].map(el => {
    const {x, y, width, height} = el.getBoundingClientRect();
    const style = getComputedStyle(el);
    let contrast = null;
    if (el.hasAttribute("data-contrast")) {
      let bg = style.backgroundColor;
      for (let parent = el.parentElement; bg === "rgba(0, 0, 0, 0)" && parent; parent = parent.parentElement) {
        bg = getComputedStyle(parent).backgroundColor;
      }
      const a = luminance(style.color), b = luminance(bg);
      contrast = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    }
    return {
      selector: "#" + el.id, box: [x, y, width, height], contrast,
      text_clipped: el.hasAttribute("data-text") && style.overflowX === "hidden" && el.scrollWidth > el.clientWidth,
      overlap_target: el.hasAttribute("data-overlap"),
      button: el.tagName === "BUTTON",
    };
  });
}
"""


@contextmanager
def playwright_captures(base_url: str, chromium_executable: Path | None = None):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError("Install the browser extra to capture screenshots with Playwright.") from exc
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chromium_executable)
        try:
            with closing(_browser_matrix(browser, base_url)) as captures:
                yield captures
        finally:
            browser.close()


def _browser_matrix(browser, base_url):
    for viewport, (width, height) in VIEWPORTS.items():
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
        try:
            for state in STATES:
                page.goto(f"{base_url}/?state={state}", wait_until="load")
                page.locator(f'body[data-state="{state}"]').wait_for()
                cues = [
                    ElementCue(**(row | {"box": tuple(row["box"])}))
                    for row in page.evaluate(MEASURE)
                ]
                yield CaptureContext(viewport, state, width, height, page.screenshot(), "image/png", tuple(cues))
        finally:
            page.close()


def fixture_captures():
    for viewport, (width, height) in VIEWPORTS.items():
        for state in STATES:
            compact = viewport == "mobile"
            heading_x, heading_y = (24, 236) if compact else (int(width * 0.58), 156)
            clipped = compact and state == "default"
            text_width = 128 if clipped else 270
            contrast = 1.92 if viewport == "tablet" and state == "settings" else 12.5
            button_x = heading_x + (width - 70 if compact and state == "checkout" else 0)
            button_y = heading_y + (15 if viewport == "desktop" and state == "default" else 40)
            cues = (
                ElementCue("#product", (24, 154, text_width, 32), text_clipped=clipped),
                ElementCue("#details", (24, 198, 250, 22), contrast=contrast),
                ElementCue("#action-title", (heading_x, heading_y, 152, 32), overlap_target=True),
                ElementCue("#primary", (button_x, button_y, 108, 40), overlap_target=True, button=True),
            )
            image = _fixture_svg(width, height, state, cues)
            yield CaptureContext(viewport, state, width, height, image, "image/svg+xml", cues)


def _fixture_svg(width, height, state, cues):
    labels = ("Trail-ready equipment bundle", "Includes a field pack and reusable flask.", "Make it yours", "Continue")
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
        f'<rect width="{width}" height="{height}" fill="#eef4f2"/>',
        f'<rect width="{width}" height="64" fill="#163832"/>',
        '<g font-family="sans-serif">',
        f'<text x="24" y="40" fill="white" font-size="20">Northstar Supply — {state}</text>',
        '<text x="24" y="110" fill="#183531">Simulated fixture capture</text>',
    ]
    for i, (cue, label) in enumerate(zip(cues, labels, strict=True)):
        x, y, w, h = cue.box
        fill = "#bbb" if cue.contrast == 1.92 else "#183531"
        if cue.button:
            svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#185a4b"/>')
            fill, x = "white", x + 18
        svg.append(f'<clipPath id="cue-{i}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>')
        svg.append(f'<text x="{x}" y="{y + 22}" fill="{fill}" clip-path="url(#cue-{i})">{label}</text>')
    return ("".join(svg) + "</g></svg>").encode()
