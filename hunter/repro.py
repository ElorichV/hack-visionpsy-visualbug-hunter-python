from hunter.models import BugFinding, CaptureContext, PlaywrightStep


def playwright_step(capture: CaptureContext, finding: BugFinding) -> PlaywrightStep:
    description = f"Open {capture.state} at {capture.width}×{capture.height} and capture {finding.selector}."
    code = f'''import os
from playwright.sync_api import sync_playwright

base_url = os.getenv("DEMO_URL", "http://127.0.0.1:8000").rstrip("/")
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={{"width": {capture.width}, "height": {capture.height}}})
    page.goto(base_url + "/?state={capture.state}")
    page.screenshot(path="repro.png")
    print(page.locator({finding.selector!r}).first.bounding_box())
    browser.close()
'''
    return PlaywrightStep(description, code)
