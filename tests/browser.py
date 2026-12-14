"""Exercise a real, signed-out Chromium browser against a running deployment."""

import os, time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

OUT = Path("output/playwright")
URL = os.getenv("APP_URL", "http://127.0.0.1:8030")


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport=dict(width=1440, height=920))
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.set_default_timeout(30000)
        expect.set_options(timeout=30000)
        started = time.monotonic()
        page.goto(URL)
        find = page.locator

        def done():
            expect(find("#export")).to_be_enabled()
            expect(find("#reader")).not_to_be_empty()

        done()
        page.screenshot(path=OUT / "review.png")
        print("Finding", find("#result .status").inner_text(), flush=True)
        expect(find(".limit")).to_contain_text("statutory recordkeeping")
        expect(find("#reader")).to_contain_text("Northstar Studio")
        find(".quote").first.click()
        expect(find(".selected")).to_contain_text("delete every copy")
        find(".limit").click()
        expect(find(".selected")).to_contain_text("encrypted archival copy")
        find("#flag").check()
        with page.expect_download() as download:
            find("#export").click()
        download.value.save_as(OUT / "counsel.md")
        note = (OUT / "counsel.md").read_text()
        for phrase in [
            "SHA-256",
            "Flagged",
            "statutory recordkeeping",
            "§2",
            "§6",
            "§7",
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
        find("summary").click()
        expect(find("details")).to_contain_text("EXCEPTION_TO")
        find("summary").click()
        find("#note").fill("Which statutory rule applies?")
        for title in [
            "Retained copies",
            "Disclosure",
            "Survival",
            "Certificate",
            "Deletion",
        ]:
            page.get_by_role("button", name=title, exact=True).click()
            done()
            print(title, find("#result .status").inner_text(), flush=True)
        expect(find("#note")).to_have_value("Which statutory rule applies?")
        expect(find("#flag")).to_be_checked()
        find("#edit").click()
        find("#remove").click()
        find("#submit").click()
        expect(find("#diff")).to_be_visible()
        page.screenshot(path=OUT / "compare.png")
        print("Comparison", find("#compare .status").all_text_contents(), flush=True)
        assert len(set(find("#compare h3").all_text_contents())) == 2
        find("#diff .close").click()
        find("#case").select_option("1")
        done()
        expect(find("#reader")).to_contain_text("Meridian")
        find("#paste").click()
        find("#field").fill(
            "§1. The Recipient must insure all sketches for forty days.\n§2. The Recipient may exhibit them only with prior written approval."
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
        with page.expect_download() as fresh:
            find("#export").click()
        fresh.value.save_as(OUT / "fresh.md")
        assert "forty days" in (OUT / "fresh.md").read_text()
        mobile = browser.new_page(
            viewport=dict(width=390, height=844), is_mobile=True, has_touch=True
        )
        mobile.goto(URL)
        expect(mobile.locator(".limit")).to_be_visible()
        expect(mobile.locator("#flag")).not_to_be_checked()
        mobile.screenshot(path=OUT / "mobile.png")
        assert mobile.evaluate("document.documentElement.scrollWidth<=innerWidth")
        mobile.locator(".limit").click()
        expect(mobile.locator(".selected")).to_be_in_viewport()
        mobile.locator("#back").click()
        expect(mobile.locator("h1")).to_be_in_viewport()
        assert not errors, errors
        browser.close()
        print("Browser flow passed", URL)


if __name__ == "__main__":
    run()
