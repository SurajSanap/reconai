import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from reconai.__main__ import main
from reconai.api import application
from reconai.contracts import Rules
from reconai.replay import RequestConflict, changes
from reconai.store import DEFAULTS, Store

BILLING = DEFAULTS[0]


def test_cli_retries_do_not_roll_back_job_edits(tmp_path, capsys):
    args = ["run", "examples/job.json", "--state", str(tmp_path), "--request-id", "cutover-1"]
    assert main(args) == 1
    initial = json.loads(capsys.readouterr().out)
    store = Store(tmp_path)
    changed = BILLING.model_copy(update={"target": "billing-control"})
    store.put(changed)
    audit = store.state()["audit"]
    assert main(args) == 1
    duplicate = json.loads(capsys.readouterr().out)
    assert duplicate.pop("reused") and duplicate == initial
    assert store.state()["audit"] == audit
    assert store.execute(BILLING.name)["decision"] == "pass"
    other = ["replay", "1", "--state", str(tmp_path), "--request-id", "cutover-2"]
    assert main(other) == 1
    assert json.loads(capsys.readouterr().out)["replay_of"] == 1
    assert main(other) == 1
    assert json.loads(capsys.readouterr().out)["reused"]


def test_four_writers_one_commit(tmp_path):
    stores = [Store(tmp_path) for _ in range(4)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda s: s.execute(BILLING.name, request_id="batch-42"), stores))
    assert [r["id"] for r in results] == [1] * 4
    assert sum(r.get("reused", False) for r in results) == 3
    state = stores[0].state()
    assert state["metrics"]["open"] == state["metrics"]["runs"] == len(state["audit"]) == 1


def test_migration_and_rollback(tmp_path):
    store = Store(tmp_path)
    original = store.execute(BILLING.name)
    # Model a v1.0 database without the additive submissions table.
    with store.session() as db:
        db.execute("DROP TABLE submissions")
    store = Store(tmp_path)
    assert store.get(1) == original
    with store.session() as db:
        db.execute(
            "CREATE TRIGGER fail_commit BEFORE INSERT ON submissions BEGIN SELECT RAISE(ABORT,'injected'); END"
        )
    with pytest.raises(sqlite3.IntegrityError):
        store.execute(BILLING.name, request_id="lost")
    assert store.receipt("lost") is None
    assert store.state()["metrics"]["runs"] == 1
    with store.session() as db:
        db.execute("DROP TRIGGER fail_commit")
    assert store.execute(BILLING.name, request_id="lost")["id"] == 2


def test_same_key_mismatches(tmp_path):
    store = Store(tmp_path)
    run = store.execute(BILLING.name, request_id="once")
    with pytest.raises(RequestConflict):
        store.execute("billing-control", request_id="once")
    with pytest.raises(RequestConflict):
        store.execute(BILLING.name, run, request_id="once")
    store.put(BILLING.model_copy(update={"rules": Rules(limit=2)}))
    with pytest.raises(RequestConflict):
        store.execute(BILLING.name, request_id="once")
    assert store.get(1) == run and store.state()["metrics"]["runs"] == 1


def test_failed_job_is_recoverable(tmp_path):
    store = Store(tmp_path)
    store.toggle(BILLING.target, False)
    first = store.execute(BILLING.name, request_id="failed")
    assert first["decision"] == "error"
    store.toggle(BILLING.target, True)
    assert store.execute(BILLING.name, request_id="failed")["decision"] == "error"
    second = store.execute(BILLING.name, first)
    assert second["changes"]["coverage"] == "unavailable" and second["decision"] == "hold"
    store.toggle(BILLING.target, False)
    assert store.execute(BILLING.name, second)["changes"]["coverage"] == "unavailable"


def test_replay_changes_and_truncation(tmp_path):
    store = Store(tmp_path)
    first = store.execute(BILLING.name)
    store.sources[BILLING.target] = store.sources["billing-control"]
    replay = store.execute(BILLING.name, first)
    diff = replay["changes"]
    assert diff["coverage"] == "complete"
    assert diff["inputs"] == {"source": "same", "target": "changed"}
    assert diff["original"]["affected_keys"] == 7
    assert diff["current"]["affected_keys"] == 0
    assert [f["change"] for f in diff["findings"]] == ["cleared"] * 7
    assert store.get(1) == first and first["status"] == "open"
    assert store.state()["metrics"]["open"] == 1
    assert [f["change"] for f in changes(replay, first)["findings"]] == ["new"] * 7
    partial = {**first, "samples": first["samples"][:1]}
    for a, b in [(partial, first), (first, partial)]:
        result = changes(a, b)
        assert result["coverage"] == "partial" and result["findings"] == []
    updated = json.loads(json.dumps(first))
    updated["samples"][2]["target"] = "26.00"
    assert [item["change"] for item in changes(first, updated)["findings"]].count("updated") == 1


@pytest.mark.parametrize("key", ["", "a/b", "1" * 129, "#secret"])
def test_invalid_keys(tmp_path, key):
    store = Store(tmp_path)
    with pytest.raises(ValueError):
        store.execute(BILLING.name, request_id=key)
    assert store.state()["metrics"]["runs"] == 0


def test_http_retry_receipt_and_conflict(tmp_path):
    store = Store(tmp_path)
    client = TestClient(application(store), base_url="http://localhost")
    client.headers.update(
        {
            "X-ReconAI": client.get("/api/v1/state").json()["session"],
            "Idempotency-Key": "request.v1-1",
        }
    )
    submit = "/api/v1/jobs/billing-close/runs"
    lookup = "/api/v1/submissions/receipt"
    replay = "/api/v1/runs/1/replay"
    assert client.get(lookup).status_code == 404
    first = client.post(submit)
    assert first.headers["Idempotency-Replayed"] == "false"
    assert client.get(lookup).json() == first.json()
    store.transition(1, "reviewing")
    repeated = client.post(submit)
    assert repeated.headers["Idempotency-Replayed"] == "true"
    assert repeated.json()["status"] == "reviewing"
    assert store.state()["metrics"]["runs"] == 1
    assert client.post(replay).status_code == 409
    client.headers.update({"Idempotency-Key": "fresh"})
    new = client.post(replay)
    assert new.json()["id"] == 2
    assert client.post(replay).json() == new.json()
    assert client.post("/api/v1/runs/2/replay").status_code == 409
    assert "request.v1-1" not in json.dumps(store.state())
    assert b"request.v1-1" not in store.path.read_bytes()
    del client.headers["Idempotency-Key"]
    assert client.get(lookup).status_code == 422
    assert client.post(submit).json()["id"] == 3
