"""Chromium checks for the reading copy, raw source, network errors and deep links."""

import os
import re
from hashlib import sha256
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

URL = os.environ.get("APP_URL", "http://127.0.0.1:8030").rstrip("/")
OUT = Path("output/after")


def run():
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        find = page.locator
        requests = []
        page.on(
            "request",
            lambda r: (
                requests.append(r.post_data_json)
                if r.url.endswith("/api/review")
                else None
            ),
        )
        expect.set_options(timeout=35000)
        page.goto(URL + "/overview.html")
        page.get_by_text("Paste an NDA").click()
        expect(find("#editor")).to_be_visible()
        assert not requests
        find("#field").fill("too short")
        find("#submit").click()
        expect(find("#editor")).to_be_visible()
        assert not requests
        find("#field").fill("")
        text = "📄 Example contract.\r\n§2.1. Storage\r\nThe Recipient must delete every copy after termination.\r\n§2.2. Storage\r\nThe Recipient must delete every copy after termination."
        find("#field").evaluate(
            """(n,s)=>{const dt=new DataTransfer();dt.setData('text/plain',s);n.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}))}""",
            text,
        )
        with page.expect_response("**/api/review", timeout=85000) as response:
            find("#submit").click()
        result = response.value.json()
        assert requests == [
            {"claim": result.get("claim", requests[0]["claim"]), "text": text}
        ]
        assert result["version"] == sha256(text.encode()).hexdigest()
        expect(find("#export")).to_be_enabled()
        assert page.url == URL + "/"
        assert (
            page.evaluate("reference.spell('§§2.1(a)–2.3 and §7')")
            == "Sections 2.1(a)–2.3 and 7"
        )
        assert page.evaluate("reference.spell('§2 and §6')") == "Sections 2 and 6"
        assert (
            page.evaluate("reference.label({text:'No reference',id:'c3',section:''})")
            == "Passage 4"
        )
        find("#full").click()
        expect(find("#reader")).to_contain_text("Section 2.2 · Storage")
        assert "§" not in find("#reader").text_content()
        find("#original").click()
        assert find("#reader").text_content() == text
        for u in result["units"]:
            assert (
                text[u["start"] : u["end"]]
                == u["text"]
                == find("#" + u["id"]).text_content()
            )
        find("#search").click()
        find("#find").fill("delete every")
        expect(find("#matches")).to_have_text("1 / 2")
        find("#find").press("Enter")
        expect(find("#matches")).to_have_text("2 / 2")
        find("#find").press("Escape")
        assert find("#reader").text_content() == text
        find(".quote").first.click()
        expect(find(".selected")).to_have_attribute(
            "id", find(".quote").first.get_attribute("data-source")
        )
        find("#toNote").click()
        find("#note").fill("Keep **this** <private> until review.")
        with page.expect_download() as dl:
            find("#export").click()
        md = dl.value.path().read_text()
        assert result["version"] in md and r"\*\*this\*\* \<private\>" in md
        spans = re.findall(r" · (\d+)–(\d+) · (c\d+) · ", md)
        assert spans
        for start, end, key in spans:
            exact = text[int(start) : int(end)]
            assert exact == next(u["text"] for u in result["units"] if u["id"] == key)
            assert "> " + exact.replace("\r\n", "\n> ") in md
        page.keyboard.press("Escape")
        for code, message in [
            (503, "Graph unavailable."),
            (503, "Local model unavailable."),
            (429, "Review queue busy."),
        ]:
            page.route(
                "**/api/review",
                lambda r, request, *, code=code, message=message: r.fulfill(
                    status=code, json={"detail": message}
                ),
                times=1,
            )
            if code == 503 and message.startswith("Graph"):
                find("#after").click()
            else:
                page.get_by_role("button", name="Retry").click()
            expect(find("#result")).to_contain_text("No finding issued")
            expect(find("#result")).to_contain_text(message)
            expect(find("#result a")).to_have_attribute("href", "/example.html")
        find("#before").click()
        expect(find("#note")).to_have_value("Keep **this** <private> until review.")
        for i, title in [
            (0, "delete every copy"),
            (2, "outside advisers"),
            (4, "deletion certificate"),
        ]:
            page.goto(URL + "/overview.html")
            page.locator(f"a[href='/?check={i}']").click()
            expect(find("#export")).to_be_enabled()
            expect(find(".question")).to_contain_text(title)
            expect(find("#compact")).to_have_value(str(i))
            assert page.url == URL + "/"
        assert not errors, errors
        browser.close()
        print("Source fidelity, raw export, retry states and overview routes passed")


if __name__ == "__main__":
    run()
