"""Responsive and keyboard regression using the saved fictional review only."""

import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from cases import CHECKS, SAMPLES

ROOT = Path("static")
ORIGIN = "http://layout.invalid"
OUT = Path("output/layout")
WIDTHS = [
    (320, 740),
    (390, 844),
    (768, 920),
    (1024, 768),
    (1366, 768),
    (1440, 900),
    (1920, 1080),
]


def run():
    saved = json.loads((ROOT / "example.json").read_text())
    calls = []

    def route(r):
        path = r.request.url.removeprefix(ORIGIN).split("?")[0]
        if path == "/api/samples":
            return r.fulfill(json={"samples": SAMPLES, "checks": CHECKS})
        if path == "/api/review":
            calls.append(r.request.post_data_json)
            return r.fulfill(json=saved)
        local = (ROOT / (path.lstrip("/") or "index.html")).resolve()
        if not local.is_relative_to(ROOT.resolve()) or not local.is_file():
            return r.abort()
        return r.fulfill(path=local)

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.route("**/*", route)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        find = page.locator
        for path, name in [("/overview.html", "home"), ("/", "review")]:
            page.goto(ORIGIN + path)
            if name == "review":
                expect(find(".limit")).to_be_visible()
            page.evaluate("document.fonts.ready")
            for width, height in WIDTHS:
                page.set_viewport_size({"width": width, "height": height})
                assert page.evaluate(
                    "document.documentElement.scrollWidth <= innerWidth"
                ), (name, width)
                assert not page.evaluate(
                    """[...document.querySelectorAll('header,nav,.bar,.foot,#result,.quote,#reader,.agreement')].filter(n=>n.clientWidth && n.scrollWidth>n.clientWidth+1).map(n=>n.id||n.className)"""
                ), (name, width)
                page.screenshot(path=OUT / f"{name}-{width}.png")
                if name == "review" and width <= 768:
                    find(".limit").press("Enter")
                    expect(find("#back")).to_be_focused()
                    expect(find(".selected")).to_be_in_viewport()
                    expect(find("#search")).to_be_in_viewport()
                    expect(find("#plus")).to_be_in_viewport()
                    page.screenshot(path=OUT / f"agreement-{width}.png")
                    find("#back").press("Enter")
                    expect(find(".limit")).to_be_focused()
                if name == "review" and width == 1366:
                    expect(find(".graphChange")).to_be_in_viewport(ratio=1)
        assert calls == [{"claim": CHECKS[0][1], "text": SAMPLES[0]["text"]}]
        expect(find(".tryEdit")).to_be_visible()
        find("#edit").click()
        find("#remove").click()
        expect(find("#editor")).to_be_visible()
        find("#changes summary").press("Enter")
        expect(find("#changes blockquote")).to_have_count(3)
        expect(find("#changes")).to_contain_text("encrypted archival copy")
        page.keyboard.press("Escape")
        expect(find("#edit")).to_be_focused()
        assert len(calls) == 1
        assert not errors, errors
        browser.close()
        print("Recorded fictional layout passed on all seven widths")


if __name__ == "__main__":
    run()
