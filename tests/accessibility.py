"""Run the local axe-core rules against real, interactive UI states. No video."""

import hashlib
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

AXE = Path(".local/qa/node_modules/axe-core/axe.min.js")
EXPECTED = "880970c081707360e64f34cea25ff91892f5bc95675b0776925b9709dd8a68bb"
URL = os.getenv("APP_URL", "http://127.0.0.1:8030")


def run():
    if not AXE.exists() or hashlib.sha256(AXE.read_bytes()).hexdigest() != EXPECTED:
        raise SystemExit("Install axe-core 4.10.3 as documented in README.md")
    failures = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 920})
        expect.set_options(timeout=45000)

        def scan(name):
            page.evaluate(AXE.read_text())
            errors = page.evaluate("""async () => {
              const report = await axe.run(document, {
                runOnly: { type: 'tag', values: ['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa'] }
              });
              return report.violations.map(item => [item.id, item.nodes.map(node => node.target)]);
            }""")
            print(name, len(errors), "violations", flush=True)
            failures.extend((name, error) for error in errors)

        page.goto(URL.rstrip("/") + "/overview.html")
        scan("Homepage")
        page.goto(URL)
        find = page.locator
        expect(find(".limit")).to_be_visible()
        page.keyboard.press("Tab")
        expect(find(".skip")).to_be_focused()
        page.keyboard.press("Enter")
        expect(find("#result")).to_be_focused()
        scan("Workspace")
        find("#result summary").press("Enter")
        expect(find("#result details")).to_have_attribute("open", "")
        scan("Graph comparison")
        find("#reviewAll").press("Enter")
        expect(find("#batchExport")).to_be_enabled()
        scan("Agreement summary")
        page.keyboard.press("Escape")
        expect(find("#reviewAll")).to_be_focused()
        for button, title in [
            ("guide", "Guide"),
            ("toNote", "Counsel note"),
            ("paste", "Paste"),
            ("resetSession", "Clear confirmation"),
        ]:
            if button in ("paste", "resetSession"):
                find("#actions").press("Enter")
            find("#" + button).press("Enter")
            scan(title)
            page.keyboard.press("Escape")
        page.set_viewport_size({"width": 375, "height": 812})
        scan("Phone")
        find(".limit").press("Enter")
        expect(find("#back")).to_be_focused()
        scan("Mobile agreement")
        find("#back").press("Enter")
        expect(find(".limit")).to_be_focused()
        find(".wider button").press("Enter")
        expect(find(".wider h3")).to_be_visible()
        expect(find(".wider")).to_be_focused()
        scan("Wider check")
        page.goto(URL.rstrip("/") + "/evaluation.html")
        expect(find("#chart b").first).to_be_visible()
        expect(find("#chart progress").first).to_be_visible()
        scan("Phone results")
        page.set_viewport_size({"width": 1440, "height": 920})
        scan("Desktop results")
        browser.close()
    if failures:
        raise SystemExit(str(failures))


if __name__ == "__main__":
    run()
