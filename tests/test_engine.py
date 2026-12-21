from decimal import Decimal

import pytest

from reconai.engine import compare
from reconai.fixtures import export, generate
from reconai.inputs import MAX_BYTES, csv_bytes, load, parse


def run(a, b, **kwargs):
    return compare(parse(csv_bytes(a)), parse(csv_bytes(b)), **kwargs)


def test_false_approval():
    report = run(*generate())
    assert report["decision"] == "hold"
    assert report["source"]["rows"] == report["target"]["rows"] == 120
    assert report["source"]["total"] == report["target"]["total"] == "6649.80"
    assert report["counts"] == {"changed": 5, "missing": 1, "duplicate": 1}
    assert report["comparable"] == 118
    assert report["affected_keys"] == 7
    assert [(s["id"], s["kind"], s["field"]) for s in report["samples"]] == [
        (f"EV-{i:06d}", kind, field)
        for i, (kind, field) in enumerate(
            [
                ("missing", "event_id"),
                ("duplicate", "event_id"),
                ("changed", "amount"),
                ("changed", "amount"),
                ("changed", "category"),
                ("changed", "occurred_at"),
                ("changed", "category"),
            ],
            1,
        )
    ]
    assert "may" in report["investigation"]["hypothesis"]
    assert report["samples"][-1]["target"] is None


@pytest.mark.parametrize("domain", ["telecom", "finance"])
@pytest.mark.parametrize("fmt", ["csv", "parquet"])
@pytest.mark.parametrize("clean", [True, False])
def test_round_trip(tmp_path, domain, fmt, clean):
    paths = []
    for name in ("first", "again"):
        folder = tmp_path / name
        export(folder, domain, clean, 120, fmt)
        paths.append([folder / f"{label}.{fmt}" for label in ("source", "target")])
    assert [p.read_bytes() for p in paths[0]] == [p.read_bytes() for p in paths[1]]
    report = compare(*map(load, paths[0]))
    assert (report["decision"] == "pass") == clean
    if clean:
        assert report["investigation"]["hypothesis"] is None
        assert not report["samples"]
    elif domain == "finance":
        assert report["counts"] == {"changed": 2, "extra": 1, "missing": 1}
        assert report["delta"] == "-14.99"
        assert not report["checks"]["total"]


def row(key="001", stamp="2026-01-01T00:00:00Z", category="SMS", amount="10"):
    return key, stamp, category, amount


def test_utc_and_exact_decimals():
    assert (
        run([row()], [row(stamp="2026-01-01T05:30:00+05:30", amount="10.00")])["decision"] == "pass"
    )
    a = [row(amount="9999999999999999.98")]
    b = [row(amount="9999999999999999.99")]
    assert run(a, b)["delta"] == "0.01"
    assert run(a, b, tolerance="0.01")["decision"] == "pass"
    assert run(a, b)["decision"] == "hold"
    assert run([row()], [row("1")])["affected_keys"] == 2


def test_total_can_fail_even_when_each_row_is_within_tolerance():
    r = run(
        [row("a"), row("b")], [row("a", amount="10.01"), row("b", amount="10.01")], tolerance="0.01"
    )
    assert r["decision"] == "hold" and not r["checks"]["total"] and r["checks"]["fields"]
    assert "Failed check: total" in r["investigation"]["facts"]


def test_duplicate_suppression_and_null_keys():
    a = [row(), row(), row(None)]
    b = [row(amount="4"), row(amount="8"), row(amount="9"), row(None)]
    report = run(a, b)
    assert report["counts"] == {"duplicate": 1, "null_key": 1}
    assert report["comparable"] == 0
    assert report["samples"][1]["target"] == "3"
    assert not report["checks"]["keys"]


@pytest.mark.parametrize("field", ["category", "amount", "stamp"])
def test_nulls_never_approve_missing_required_fields(field):
    empty = [row(**{field: None})]
    assert run(empty, empty)["counts"] == {"required": 1}
    assert run(empty, empty)["decision"] == "hold"
    assert run(empty, [row()])["counts"] == {"changed": 1}


def test_limit_applies_after_comparison():
    a, b = generate(clean=True, size=250)
    b[-1] = row(a[-1][0])
    r = run(a, b[::-1], limit=1)
    assert r["finding_count"] == 3
    assert len(r["samples"]) == 1 and r["samples"][0]["id"] == "EV-000250"


@pytest.mark.parametrize(
    "bad",
    [
        row(stamp="2026-01-01"),
        row(stamp="2026-01-01T00:00:00.0000001Z"),
        row(stamp="2026-01-01T00:00:00-00:00"),
        row(stamp="2026-01-01T00:00:00+01:60"),
        row(amount="4.123"),
        row(amount="NaN"),
        row(amount="1e4"),
        row(key=" "),
        row(key="x" * 129),
    ],
)
def test_malformed_rows(bad):
    with pytest.raises(ValueError):
        parse(csv_bytes([bad]))


@pytest.mark.parametrize(
    "raw", [b"wrong,columns", csv_bytes([]), csv_bytes([]) + b"one,two", b"x" * (MAX_BYTES + 1)]
)
def test_invalid_schema_and_bounds(raw):
    with pytest.raises(ValueError):
        parse(raw)


def test_no_arbitrary_sql():
    data = [row("id'); DROP TABLE src; --", category="'\",quoted")]
    assert run(data, data)["decision"] == "pass"


def test_cash_sign():
    r = run([row(amount="-100.10")], [row(amount="-100.20")])
    assert Decimal(r["delta"]) == Decimal("-0.10")


@pytest.mark.parametrize(
    "kwargs", [{"limit": 0}, {"limit": 101}, {"tolerance": "-0.01"}, {"tolerance": "NaN"}]
)
def test_invalid_rules(kwargs):
    with pytest.raises(ValueError):
        run([row()], [row()], **kwargs)
