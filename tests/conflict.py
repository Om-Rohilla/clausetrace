"""Synthetic UI regression. No network, provider, real predictions or benchmark scores."""

from dataclasses import asdict
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from cases import CHECKS, SAMPLES
from graph import digest, units


def run():
    text = SAMPLES[0]["text"]
    passages = [asdict(u) for u in units(text)]

    def route(request):
        path = request.request.url.split(".invalid/")[1]
        if path == "api/samples":
            return request.fulfill(json={"samples": SAMPLES, "checks": CHECKS})
        if path != "api/review":
            files = {
                "",
                "shared.js",
                "icons.svg",
                "review.js",
                "style.css",
                "mark.svg",
                "impact.css",
                "impact.js",
            }
            if path not in files:
                return request.abort()
            return request.fulfill(path=Path("static") / (path or "index.html"))
        wide = request.request.post_data_json.get("expanded", False)
        ids = [u["id"] for u in passages[: 8 if wide else 3]]
        return request.fulfill(
            json={
                "model": "synthetic",
                "version": digest(text),
                "run": "wide" if wide else "first",
                "ms": 0,
                "error": None,
                "warnings": [],
                "units": passages,
                "paths": [],
                "related": [],
                "seeds": ids,
                "ids": ids,
                "added": [],
                "displaced": [],
                "cite": ["c2"] if not wide else [],
                "label": "NotMentioned" if wide else "Entailment",
                "passage_limit": 12 if wide else 3,
            }
        )

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.route("**/*", route)
        page.goto("http://test.invalid/")
        find = page.locator
        expect(find(".verdict .status")).to_have_text("Supported")
        find("#toNote").click()
        find("#note").fill("Ask counsel.")
        page.keyboard.press("Escape")
        find(".wider button").click()
        expect(find(".verdict .status")).to_have_text("Needs review")
        expect(find(".wider")).to_contain_text("First check — Supported")
        expect(find(".wider")).to_contain_text("No decisive language found")
        expect(find("#note")).to_have_value("Ask counsel.")
        find("#toNote").click()
        with page.expect_download() as receipt:
            find("#export").click()
        note = receipt.value.path().read_text()
        assert all(
            t in note
            for t in [
                "**Needs review**",
                "Ask counsel.",
                "First check — Supported",
                "Wider check — No decisive language found",
                "Run first.",
                "Run wide.",
            ]
        )
        browser.close()
        print("Synthetic conflict flagged and preserved in export")


if __name__ == "__main__":
    run()
