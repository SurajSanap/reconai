"""Runnable adapter exercise. This registry change exists only in the test process."""

import json

import pytest

from reconai.connectors import READERS, Source, catalog, read, records
from reconai.store import DEFAULTS


def test_extension_contract(monkeypatch):
    rows = [("001", "2026-03-01T01:30:00+01:30", "SMS", "0.10")]
    monkeypatch.setitem(READERS, "fixture", lambda config: records(rows))
    result = read(Source(kind="fixture", location="local"), DEFAULTS[0])
    assert result.rows == [("001", "2026-03-01T00:00:00Z", "SMS", "0.10")]
    with pytest.raises(ValueError):
        records(rows + [("002", None, None, 0.1)])
    with pytest.raises(ValueError):
        records([])


def test_manifest_required(tmp_path):
    assert len(catalog("examples/catalog.json")) == 11
    path = tmp_path / "catalog.json"
    path.write_text(json.dumps({"feed": {"kind": "csv", "location": "out/x.csv"}}))
    with pytest.raises(ValueError):
        catalog(path)


def test_missing_rows_block_schema_drift(tmp_path):
    csv = tmp_path / "events.csv"
    csv.write_text("event_id,occurred_at,amount,category\n01,2026-03-01T00:00:00Z,0.01,SMS\n")
    with pytest.raises(ValueError, match="schema mismatch"):
        read(Source(kind="csv", location=str(csv)), DEFAULTS[0])
