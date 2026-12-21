import json
import threading
import urllib.error
import urllib.request

import pytest

from reconai.demo import server


@pytest.fixture
def base():
    with server(0) as httpd:
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{httpd.server_port}"
        finally:
            httpd.shutdown()
            thread.join()


def test_routes(base):
    for name in ("telecom", "finance"):
        for mode, expected in [("incident", "hold"), ("clean", "pass")]:
            with urllib.request.urlopen(base + f"/api/reports/{name}-{mode}") as response:
                assert json.load(response)["decision"] == expected
                assert "default-src 'self'" in response.headers["Content-Security-Policy"]
    for path in ("/../README.md", "/api/reports/other", "/api/reports/telecom-clean?sql=select"):
        with pytest.raises(urllib.error.HTTPError, match="404"):
            urllib.request.urlopen(base + path)
    with pytest.raises(urllib.error.HTTPError, match="501"):
        urllib.request.urlopen(base + "/", data=b"blocked")


@pytest.mark.browser
def test_review(base, tmp_path):
    import os
    from pathlib import Path

    from playwright.sync_api import expect, sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=os.getenv("BROWSER_CHANNEL", "chrome"))
        for width in (1360, 390):
            page = browser.new_page(viewport={"width": width, "height": 960})
            page.goto(base)
            expect(page.locator("#items tr")).to_have_count(7)
            assert page.locator("body").evaluate("(body) => body.scrollWidth <= innerWidth")
            if os.getenv("SCREENSHOTS"):
                page.screenshot(path=f"docs/review-{width}.png", full_page=True)
            page.get_by_role("button", name="Duplicate 1").click()
            expect(page.locator("#items tr")).to_have_count(1)
            expect(page.locator("#items")).to_contain_text("EV-000002")
            page.locator("#scenario").select_option("finance-incident")
            expect(page.locator("#items tr")).to_have_count(4)
            with page.expect_download() as download:
                page.locator("#download").click()
            path = Path(tmp_path) / "finance.json"
            download.value.save_as(path)
            assert json.loads(path.read_text())["delta"] == "-14.99"
            page.locator("#scenario").select_option("telecom-clean")
            expect(page.locator("#empty")).to_be_visible()
            expect(page.locator("#summary")).to_contain_text("All checks passed")
            page.close()
        browser.close()
