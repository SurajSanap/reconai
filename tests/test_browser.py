import os
import socket
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import pytest
import uvicorn
from playwright.sync_api import expect, sync_playwright

from reconai.api import application
from reconai.store import Store
from tools.static_demo import build

pytestmark = pytest.mark.browser


@pytest.fixture
def web(tmp_path):
    db = Store(tmp_path)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        config = uvicorn.Config(application(db), log_level="warning")
        service = uvicorn.Server(config)
        thread = threading.Thread(target=service.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if service.started:
                    break
                time.sleep(0.05)
            yield f"http://127.0.0.1:{sock.getsockname()[1]}"
        finally:
            service.should_exit = True
            thread.join(timeout=5)


@pytest.fixture
def browser():
    with sync_playwright() as pw:
        chrome = pw.chromium.launch(channel=os.getenv("BROWSER_CHANNEL", "chrome"))
        yield chrome
        chrome.close()


@pytest.mark.parametrize("width", [1360, 390])
def test_operations(web, browser, width):
    page = browser.new_page(viewport={"width": width, "height": 960})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(web)

    def press(name):
        page.get_by_role("button", name=name, exact=True).first.click(timeout=4000)

    def fits():
        assert page.locator("body").evaluate("(body)=>body.scrollWidth<=innerWidth")

    press("Run comparison")
    expect(page.locator("main")).to_contain_text("EV-000002")
    page.locator("#findingFilter").select_option("duplicate")
    expect(page.locator("tbody tr")).to_have_count(1)
    fits()
    press("Lineage")
    expect(page.locator("main")).to_contain_text("Snapshot fingerprints")
    fits()
    press("Investigation")
    expect(page.locator("main")).to_contain_text("SELECT event_id")
    if os.getenv("SCREENSHOTS"):
        page.screenshot(path=f"docs/investigation-{width}.png", full_page=True)
    press("Start review")

    def slow_review(route):
        time.sleep(0.25)
        route.continue_()

    page.route("**/api/v1/runs/1", slow_review)
    press("Resolve review")
    expect(page.get_by_role("button", name="Reopen")).to_be_visible()
    press("Replay")
    expect(page.locator("main")).to_contain_text("Same inputs")
    with page.expect_download() as download:
        press("Export JSON")
    assert download.value.suggested_filename == "reconai-2.json"
    press("Incidents")
    expect(page.locator("main")).to_contain_text("resolved")
    press("Sources")
    press("Disable")
    press("Enable")
    press("Jobs")
    page.locator("input[name=name]").fill("trial")
    page.locator("select[name=target]").select_option("billing-control")
    press("Save job")
    expect(page.locator("#alert")).to_contain_text("Saved trial")
    press("Run comparison")
    expect(page.locator("main")).to_contain_text("pass")
    press("History")
    page.locator("#historyFilter").select_option("trial")
    expect(page.locator("tbody tr")).to_have_count(1)
    press("System health")
    expect(page.locator("main")).to_contain_text("Activity log")
    press("Settings")
    page.locator("select[name=investigator]").select_option("rules")
    press("Save settings")
    expect(page.locator("#alert")).to_contain_text("Settings saved")
    press("Overview")
    expect(page.locator("main")).to_contain_text("#3")
    fits()
    assert not errors
    page.close()


def test_public_site(tmp_path, browser):
    build(tmp_path / "demo")
    with ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(tmp_path))
    ) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            for width in [1360, 390]:
                page = browser.new_page(viewport={"width": width, "height": 940})
                page.goto(f"http://127.0.0.1:{server.server_port}/demo/")
                expect(page.locator("#environment")).to_have_text("Read-only demo")
                expect(page.locator("#job")).to_have_count(0)
                if os.getenv("SCREENSHOTS"):
                    page.screenshot(path=f"docs/release/overview-{width}.png", full_page=True)
                page.get_by_role("button", name="Compare replay").click()
                expect(page.locator("main")).to_contain_text("Replay #5 compared with #4")
                expect(page.get_by_text("cleared", exact=True)).to_have_count(7)
                assert page.locator("body").evaluate("(body)=>body.scrollWidth<=innerWidth")
                if os.getenv("REPLAY_SCREENSHOTS"):
                    page.screenshot(path=f"docs/release/replay-{width}.png", full_page=True)
                page.get_by_role("button", name="Open original #4").click()
                expect(page.locator("main")).to_contain_text("EV-000001")
                expect(page.get_by_text("Start review")).to_have_count(0)
                page.close()
        finally:
            server.shutdown()
            thread.join()


def test_request_lost_after_commit(web, browser):
    page = browser.new_page()
    page.goto(web)

    def lose_response(route):
        assert route.request.headers.get("idempotency-key")
        response = route.fetch()
        assert response.status == 200
        route.abort()

    page.route("**/api/v1/jobs/billing-close/runs", lose_response, times=1)
    page.get_by_role("button", name="Run comparison").click()
    expect(page.get_by_text("Find result")).to_be_visible()
    page.reload()
    page.get_by_role("button", name="Find result").click()
    expect(page.locator("main")).to_contain_text("EV-000002")
    expect(page.locator("#recovery")).to_be_hidden()
    page.get_by_role("button", name="History", exact=True).click()
    expect(page.locator("tbody tr")).to_have_count(1)
    page.close()
