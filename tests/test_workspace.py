import json
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import duckdb
import pytest
from fastapi.testclient import TestClient

from reconai import contracts
from reconai.api import application
from reconai.connectors import Source, catalog, read
from reconai.contracts import Job, Rules, Window
from reconai.engine import reconcile
from reconai.fixtures import generate
from reconai.inputs import csv_bytes, parse, stage
from reconai.store import DEFAULTS, Store


def pair(rows):
    return [parse(csv_bytes(side)) for side in rows]


def test_replay_after_late_events_and_deletes(monkeypatch):
    monkeypatch.setattr(contracts, "digest", lambda row: "collision")
    src, tgt = generate()
    checkpoint = {}
    for side in [src, tgt, tgt[::-1], tgt[1:], tgt + [tgt[10]], src]:
        inputs = pair((src, side))
        full = reconcile(*inputs, Rules(mode="exact"))[0]
        current, checkpoint = reconcile(*inputs, Rules(), checkpoint)
        screened = reconcile(*inputs, Rules(mode="hash"))[0]
        for report in (screened, current):
            assert {k: v for k, v in report.items() if k not in ("rules", "screened")} == {
                k: v for k, v in full.items() if k not in ("rules", "screened")
            }


def test_composite_optional_and_tolerances():
    a, b = generate(clean=True)
    b[0] = (*a[0][:2], None, "15.01")
    rules = Rules(
        required=["event_id", "amount", "occurred_at"], compare=["amount"], row_tolerance="0.01"
    )
    report, _ = reconcile(*pair((a, b)), rules)
    assert (
        report["decision"] == "hold"
        and report["checks"]["required"]
        and not report["checks"]["total"]
    )
    assert (
        reconcile(*pair((a, b)), rules.model_copy(update={"total_tolerance": "0.01"}))[0][
            "decision"
        ]
        == "pass"
    )
    b[0] = (*a[0][:2], "Other", "15")
    report, _ = reconcile(
        *pair((a, b)), Rules(key=["category", "event_id"], compare=["amount", "occurred_at"])
    )
    assert report["counts"] == {"missing": 1, "extra": 1}


@pytest.mark.parametrize(
    "bad",
    [
        {"sql": "anything"},
        {"version": 2},
        {"currency": "EUR"},
        {"rules": {"limit": 0}},
        {"rules": {"row_tolerance": "-1"}},
        {"rules": {"key": ["category"]}},
        {"rules": {"compare": ["amount", "amount"]}},
        {"window": {"start": "2026-03-02T00:00:00Z"}},
        {"source": "../x"},
        {"target": "rated-events"},
    ],
)
def test_bad_contract(bad):
    with pytest.raises(ValueError):
        Job.model_validate({**DEFAULTS[0].model_dump(), **bad})


def test_closure_and_boundary():
    with pytest.raises(ValueError):
        Source(kind="csv", location="x.csv", watermark="2026-03-01T23:59:59Z")
    cfg = Source(
        kind="fixture", location="telecom/source", window=Window(end="2026-03-01T00:01:59Z")
    )
    with pytest.raises(ValueError):
        read(cfg, DEFAULTS[0].model_copy(update={"window": cfg.window}))
    with pytest.raises(ValueError):
        Source(kind="duckdb", location="a", table="events;drop")


def test_duckdb(tmp_path):
    path = tmp_path / "bank.duckdb"
    source = pair(generate())[0]
    with duckdb.connect(str(path)) as db:
        stage(db, source, "src")
        db.execute("CREATE TABLE events AS FROM src")
        db.execute("CREATE VIEW alias AS FROM events")
    cfg = Source(kind="duckdb", location=str(path))
    assert read(cfg, DEFAULTS[0]).rows == source.rows
    with pytest.raises(ValueError):
        read(cfg.model_copy(update={"table": "alias"}), DEFAULTS[0])


def test_rest_fixed_destination(monkeypatch):
    class Feed(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200 if self.path == "/events" else 302)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(
                b'[{"amount":"0.02","event_id":"011","category":"SMS","occurred_at":"2026-03-01T00:00:00Z"}]'
            )

    cfg = Source(kind="rest", location="RECONAI_FEED")
    with HTTPServer(("127.0.0.1", 0), Feed) as feed:
        thread = threading.Thread(target=feed.serve_forever, daemon=True)
        thread.start()
        try:
            url = f"http://127.0.0.1:{feed.server_port}"
            monkeypatch.setenv(cfg.location, url + "/events")
            assert read(cfg, DEFAULTS[0]).rows[0][0] == "011"
            for bad in (url + "/redirect", url + "?q=read", "http://example.org"):
                monkeypatch.setenv(cfg.location, bad)
                with pytest.raises(ValueError):
                    read(cfg, DEFAULTS[0])
        finally:
            feed.shutdown()
            thread.join()


@pytest.mark.skipif(not os.getenv("RECONAI_TEST_PG"), reason="isolated Postgres service in CI")
def test_select_only_postgres():
    config = Source(kind="postgres", location="RECONAI_TEST_PG")
    assert read(config, DEFAULTS[0]).rows[0][0] == "001"
    with pytest.raises(ValueError, match="SELECT-only"):
        read(config.model_copy(update={"table": "writable"}), DEFAULTS[0])


def test_history_recovery_and_replay(tmp_path):
    state = Store(tmp_path)
    first = state.execute("billing-close")
    assert first["decision"] == "hold" and first["screened"] == 0
    state = Store(tmp_path)
    assert state.execute("billing-close")["screened"] == 113
    changed = DEFAULTS[0].model_copy(update={"target": "billing-control"})
    state.put(changed)
    clean = state.execute("billing-close")
    assert clean["decision"] == "pass" and clean["screened"] == 0
    replay = state.execute("billing-close", first)
    assert replay["same_inputs"] and replay["decision"] == "hold" and replay["screened"] == 0
    assert state.execute("billing-close")["screened"] == 120
    assert state.get(first["id"]) == first


def test_invalid_input_blocks_and_redacts(tmp_path):
    sources = catalog()
    sources["billing-ledger"] = Source(kind="csv", location="private-not-found.csv")
    state = Store(tmp_path, sources)
    result = state.execute("billing-close")
    assert result["decision"] == "error" and result["phase"] == "target"
    assert "private-not-found" not in json.dumps([state.state(), result])
    assert state.state()["metrics"]["open"] == 1


def test_api_and_boundaries(tmp_path):
    client = TestClient(application(Store(tmp_path)), base_url="http://localhost")
    endpoint = "/api/v1"
    token = client.get(endpoint + "/state").json()["session"]
    assert client.get("/health", headers={"host": "example.org"}).status_code == 400
    assert (
        client.get(endpoint + "/state", headers={"sec-fetch-site": "cross-site"}).status_code == 403
    )
    url = endpoint + "/jobs/billing-close/runs"
    assert client.post(url).status_code == 403
    client.headers.update({"x-reconai": token})
    assert client.post(url, headers={"origin": "https://example.org"}).status_code == 403
    assert client.post(url, content="a" * 9000).status_code == 413
    assert client.put(endpoint + "/jobs", json={"sql": "x"}).status_code == 422
    assert client.put(endpoint + "/jobs", json=DEFAULTS[0].model_dump()).is_success
    assert client.post(url).json()["affected_keys"] == 7
    path = endpoint + "/runs/1"
    assert client.patch(path, json={"status": "resolved"}).status_code == 422
    for status in ("reviewing", "resolved", "open"):
        assert client.patch(path, json={"status": status}).json()["status"] == status
        assert client.get(path).json()["decision"] == "hold"
    assert client.post(path + "/replay").json()["same_inputs"]
    assert client.put(endpoint + "/sources/rated-events", json={"active": False}).is_success
    assert client.post(url).json()["decision"] == "error"
    assert client.get(endpoint + "/state").json()["metrics"]["errors"] == 1
    assert client.get("/openapi.json").is_success


def test_write_limit(tmp_path):
    client = TestClient(application(Store(tmp_path), rate=1), base_url="http://127.0.0.1")
    client.headers.update({"x-reconai": client.get("/api/v1/state").json()["session"]})
    assert client.put("/api/v1/settings", json={}).is_success
    assert client.put("/api/v1/settings", json={}).status_code == 429
