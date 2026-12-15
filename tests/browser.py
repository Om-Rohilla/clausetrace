"""Exercise a real, signed-out Chromium browser against a running deployment."""

import os
import time
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

OUT = Path("output/playwright")
URL = os.getenv("APP_URL", "http://127.0.0.1:8030")


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 920})
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.set_default_timeout(30000)
        expect.set_options(timeout=30000)
        started = time.monotonic()
        page.goto(URL.rstrip("/") + "/overview.html")
        expect(page.locator("h1")).to_have_text("Check a promise against an NDA")
        with page.expect_response("**/api/review") as recorded:
            page.get_by_text("Open sample review").click()
        (OUT / "example.json").write_bytes(recorded.value.body())
        find = page.locator

        def done():
            expect(find("#export")).to_be_enabled()
            expect(find("#reader")).not_to_be_empty()

        done()
        expect(find(".selected")).to_be_in_viewport()
        assert page.evaluate("document.documentElement.scrollHeight<=innerHeight+1")
        expect(find(".graphChange")).to_contain_text("Section 6")
        expect(find("#reviewAll")).to_be_enabled()
        page.screenshot(path=OUT / "review.png")
        print("Finding", find("#result .status").inner_text(), flush=True)
        expect(find(".limit")).to_contain_text("Section 6 · Records")
        expect(find(".selected")).to_contain_text("statutory recordkeeping")
        find("#full").click()
        expect(find("#reader")).to_contain_text("Northstar Studio")
        find(".quote").first.click()
        expect(find(".selected")).to_contain_text("delete every copy")
        find(".limit").click()
        expect(find(".selected")).to_contain_text("encrypted archival copy")
        find("#toNote").click()
        find("#flag").check()
        with page.expect_download() as download:
            find("#export").click()
        download.value.save_as(OUT / "counsel.md")
        note = (OUT / "counsel.md").read_text()
        assert "\u00a7" not in note
        for phrase in [
            "SHA-256",
            "Flagged",
            "statutory recordkeeping",
            "Section 2",
            "Section 6",
            "Section 7",
            "EXCEPTION_TO",
            "Question for counsel",
        ]:
            assert phrase in note, phrase
        print(
            "Automated opening to verified download",
            round(time.monotonic() - started, 2),
            "s",
            flush=True,
        )
        page.keyboard.press("Escape")
        original = find("#reader").text_content()
        find("#search").click()
        find("#find").fill("Recipient")
        expect(find("mark.hit")).to_have_count(1)
        find("#next").click()
        expect(find("#matches")).to_contain_text("2 /")
        find("#prev").click()
        find("#find").fill("missing-term-421")
        expect(find("#matches")).to_have_text("No matches")
        find("#clear").click()
        assert find("#reader").text_content() == original
        find("#plus").click()
        expect(find("#reset")).to_have_text("110%")
        find("#minus").click()
        expect(find("#reset")).to_have_text("100%")
        find("#guide").click()
        expect(find("#guideDialog")).to_be_visible()
        page.keyboard.press("Escape")
        find("#flagged").click()
        expect(find(".savedItem")).to_have_count(1)
        find(".savedItem").click()
        find("#toNote").click()
        expect(find("#note")).to_be_focused()
        page.keyboard.press("Escape")
        find("#result summary").click()
        expect(find("#result details")).to_contain_text("EXCEPTION_TO")
        find("#result summary").click()
        find("#toNote").click()
        find("#note").fill("Which statutory rule applies?")
        page.keyboard.press("Escape")
        # Exercise recovery from a failed batch request without altering stored findings.
        page.route("**/api/review", lambda route: route.abort(), times=1)
        find("#reviewAll").focus()
        page.keyboard.press("Enter")
        expect(find("#batchStop")).to_have_text("Resume")
        expect(find("#batchExport")).to_be_disabled()
        find("#batchStop").click()
        expect(find("#batchExport")).to_be_enabled()
        expect(find(".batchRow:enabled")).to_have_count(5)
        expect(find("#batchList")).to_contain_text("ten business days")
        page.screenshot(path=OUT / "summary.png")
        with page.expect_download() as summary:
            find("#batchExport").click()
        summary.value.save_as(OUT / "all.md")
        combined = (OUT / "all.md").read_text()
        assert (
            combined.count("SHA-256") == 5
            and "Which statutory rule applies?" in combined
        )
        find(".batchRow").nth(1).click()
        expect(find("#result .question")).to_contain_text("archival copy")
        expect(find("#reviewAll")).to_contain_text("View 5 results")
        for title in [
            "Retained copies",
            "Disclosure",
            "Survival",
            "Certificate",
            "Deletion",
        ]:
            find("#compact").select_option(label=title)
            done()
            print(title, find("#result .status").inner_text(), flush=True)
        expect(find("#note")).to_have_value("Which statutory rule applies?")
        expect(find("#flag")).to_be_checked()
        expect(find(".tryEdit")).to_be_visible()
        find("#edit").click()
        find("#remove").click()
        expect(find("#changes")).to_contain_text(
            "Section 6 and references in Sections 2 and 7"
        )
        find("#changes summary").click()
        expect(find("#changes blockquote")).to_have_count(3)
        expect(find("#changes")).to_contain_text("solely for statutory recordkeeping")
        expect(find("#field")).not_to_have_value(original)
        assert "Section 6" not in find("#field").input_value()
        find("#submit").click()
        expect(find("#diff")).to_be_visible()
        page.screenshot(path=OUT / "compare.png")
        print("Comparison", find("#compare .status").all_text_contents(), flush=True)
        assert len(set(find("#compare h3").all_text_contents())) == 2
        find("#diff .close").click()
        find("#case").select_option("1")
        done()
        find("#full").click()
        expect(find("#reader")).to_contain_text("Meridian")
        find("#actions").click()
        find("#paste").click()
        find("#field").fill(
            "Section 1. The Recipient must insure all sketches for forty days.\nSection 2. The Recipient may exhibit them only with prior written approval."
        )
        find("#submit").click()
        done()
        find("#custom").click()
        find("#field").fill("The Recipient must insure all sketches for forty days.")
        find("#submit").click()
        done()
        expect(find(".claim")).to_contain_text("forty days")
        expect(find("#reader")).not_to_contain_text("Northstar")
        print("New claim", find("#result .status").inner_text(), flush=True)
        find(".quote").first.click()
        expect(find(".selected")).to_contain_text("sketches")
        find("#toNote").click()
        with page.expect_download() as fresh:
            find("#export").click()
        fresh.value.save_as(OUT / "fresh.md")
        assert "forty days" in (OUT / "fresh.md").read_text()
        page.keyboard.press("Escape")
        mobile = browser.new_page(
            viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True
        )
        mobile.goto(URL)
        expect(mobile.locator(".limit")).to_be_visible()
        expect(mobile.locator("#flag")).not_to_be_checked()
        mobile.screenshot(path=OUT / "mobile.png")
        assert mobile.evaluate("document.documentElement.scrollWidth<=innerWidth")
        mobile.locator(".limit").click()
        expect(mobile.locator(".selected")).to_be_in_viewport()
        mobile.locator("#back").click()
        expect(mobile.locator(".question")).to_be_in_viewport()
        mobile.locator("#compact").select_option("1")
        expect(mobile.locator("#result .status")).to_have_text("Supported")
        for width in [320, 375, 768, 851, 1024, 1040, 1280, 1536]:
            page.set_viewport_size({"width": width, "height": 800})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                width
            )
            assert page.locator("nav").evaluate("n=>n.scrollWidth<=n.clientWidth+1"), (
                width
            )
        page.set_viewport_size({"width": 1440, "height": 900})
        with page.expect_popup() as popup:
            find("header .resultsLink").click()
        results = popup.value
        expect(results.locator("#chart")).to_contain_text("55.09%")
        expect(results.locator("#chart")).to_contain_text("54.33%")
        expect(results.locator("#outcomes")).to_contain_text("2,033")
        expect(results.locator("#study")).to_be_visible()
        expect(results.locator("#devRows tr")).to_have_count(2)
        expect(results.locator("#devRows")).to_contain_text("Qwen 3.5 9B")
        results.screenshot(path=OUT / "evaluation.png", full_page=True)
        results.set_viewport_size({"width": 350, "height": 800})
        assert results.evaluate("document.documentElement.scrollWidth<=innerWidth")
        results.close()
        find("#actions").click()
        find("#resetSession").click()
        find("#clearDialog .close").click()
        expect(find(".claim")).to_contain_text("forty days")
        find("#actions").click()
        find("#resetSession").click()
        with page.expect_navigation():
            find("#confirmClear").click()
        done()
        expect(find("#case option")).to_have_count(2)
        expect(find("#reader")).to_contain_text("Northstar")
        expect(find("#flagCount")).to_have_text("0")
        find("#toNote").click()
        find("#note").fill("Keep this question through both reads.")
        find("#flag").check()
        page.keyboard.press("Escape")
        page.route("**/api/review", lambda route: route.abort(), times=1)
        find(".wider button").click()
        expect(find(".wider button")).to_have_text("Retry wider check")
        expect(find("#note")).to_have_value("Keep this question through both reads.")
        find(".wider button").press("Enter")
        expect(find(".wider h3")).to_contain_text("8 of 8")
        expect(find(".wider")).to_be_focused()
        expect(find("#flag")).to_be_checked()
        expect(find(".wider")).to_contain_text("First check")
        page.screenshot(path=OUT / "wider.png")
        find("#toNote").click()
        with page.expect_download() as expanded:
            find("#export").click()
        expanded.value.save_as(OUT / "expanded.md")
        wide = (OUT / "expanded.md").read_text()
        for phrase in [
            "Keep this question through both reads.",
            "3 of 8",
            "8 of 8",
            "## Wider check",
            "qwen",
        ]:
            assert phrase in wide, phrase
        print("Wider check", find(".wider p").first.inner_text(), flush=True)
        page.keyboard.press("Escape")
        # A longer input starts with a twelve-passage budget.
        find("#actions").click()
        find("#paste").click()
        find("#field").fill(
            "\n".join(
                f"Section {i}. Shipment\nThe Recipient must insure shipment {i} for twenty days."
                for i in range(1, 16)
            )
        )
        find("#submit").click()
        done()
        expect(find("#evidence")).to_contain_text("12 of 15")
        expect(find(".wider")).to_have_count(0)
        assert not errors, errors
        browser.close()
        print("Browser flow passed", URL)


if __name__ == "__main__":
    run()
