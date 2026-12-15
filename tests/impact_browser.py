"""End-to-end checks with real SelfGraph, HydraDB, Qwen and fictional inputs."""

import hashlib
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from tests.accessibility import AXE, EXPECTED

URL = os.getenv("APP_URL", "http://127.0.0.1:8030").rstrip("/")
OUT = Path("output/playwright/impact")


def run():
    assert hashlib.sha256(AXE.read_bytes()).hexdigest() == EXPECTED
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        page = b.new_page(viewport={"width": 1440, "height": 900})
        expect.set_options(timeout=45000)
        find = page.locator
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))

        def scan(name):
            page.screenshot(path=OUT / f"{name}.png")
            page.evaluate(AXE.read_text())
            issues = page.evaluate(
                """async()=> (await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})).violations.map(i=>[i.id,i.nodes.map(n=>n.target)])"""
            )
            assert not issues, issues
            print(name, "pass", flush=True)

        page.goto(URL + "/overview.html")
        page.get_by_text("Open sample review").click()
        expect(find(".tryEdit")).to_be_visible()
        assert "\u00a7" not in find("#reader").text_content()
        scan("review")
        page.route(
            "**/api/impact",
            lambda route: route.fulfill(
                status=503, json={"detail": "Graph unavailable"}
            ),
            times=1,
        )
        find(".tryEdit").press("Enter")
        expect(find("#impactBody")).to_contain_text("No impact report issued")
        with page.expect_response("**/api/impact") as data:
            page.get_by_text("Retry trace").click()
        trace = data.value.json()
        assert trace["removed"] == ["6"]
        expect(find(".broken")).to_have_count(2)
        expect(find("#impactDetail")).to_contain_text("REFERENCES")
        expect(find("#impactDetail mark")).to_have_text("Section 6")
        scan("missing")
        find('[data-section="7"]').click()
        expect(find("#impactDetail")).to_contain_text("SURVIVES")
        find('[data-section="3"]').click()
        expect(find(".edge")).to_have_count(2)
        scan("indirect")
        find(".impactProof summary").click()
        expect(find(".impactProof")).to_contain_text("EXCEPTION_TO")
        expect(find(".impactProof")).to_contain_text("MATCH (a)-[r:RELATES]->(b)")
        find(".impactProof summary").click()
        for w in (320, 390, 768, 1024, 1366, 1440, 1920):
            page.set_viewport_size({"width": w, "height": 768 if w == 1366 else 860})
            assert find("#impact").evaluate("d=>d.scrollWidth<=d.clientWidth+1"), w
            if w == 390:
                scan("mobile")
        page.set_viewport_size({"width": 1440, "height": 900})
        page.get_by_text("Preview reference edits").click()
        expect(find("#impactBody")).to_contain_text("Both references have been removed")
        expect(find(".broken")).to_have_count(0)
        expect(find("#impactDetail")).to_contain_text("Proposed copy")
        scan("proposed")
        page.get_by_text("Run check on copy").click()
        expect(find("#diff")).to_be_visible()
        expect(find("#impactSummary")).to_contain_text("0 unresolved references")
        scan("comparison")
        find("#compareNote").click()
        expect(find("#note")).to_be_focused()
        find("#flag").check()
        question = "If we remove the archive exception, which confidentiality duties should continue after the deal ends?"
        find("#note").fill(question)
        with page.expect_download() as receipt:
            find("#export").click()
        md = receipt.value.path().read_text()
        assert (
            "Change impact" in md
            and trace["original"]["version"] in md
            and "Section 6 removed" in md
            and "statutory recordkeeping" in md
        )
        assert "SURVIVES" in md and question in md and "Flagged" in md
        assert "\u00a7" not in md and "Section 7. Continuing duties" in md
        receipt.value.save_as(OUT / "revision.md")
        page.keyboard.press("Escape")
        page.get_by_text("View change impact").click()
        expect(find("#impact")).to_be_visible()
        page.keyboard.press("Escape")
        find("#case").select_option("0")
        expect(find(".tryEdit")).to_be_visible()
        find("#case").select_option("1")
        expect(find("#edit")).to_be_enabled()
        find("#edit").click()
        find("#field").fill(
            find("#field").input_value().replace("two years", "three years")
        )
        find("#previewImpact").click()
        expect(find("#impactDetail")).to_contain_text("three years")
        expect(find("#impactDetail")).to_contain_text("two years")
        page.keyboard.press("Escape")
        expect(find("#editor")).to_be_visible()
        assert "three years" in find("#field").input_value()
        assert not errors, errors
        print(
            "Original, broken references, repaired draft, download and second sample passed",
            URL,
        )
        b.close()


if __name__ == "__main__":
    run()
