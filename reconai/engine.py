"""Read-only comparison contract and deterministic, evidence-bounded triage."""

from decimal import Decimal
from pathlib import Path

from .contracts import Rules, keyed, screen
from .inputs import COLUMNS, Snapshot, database, money, stage

SQL = Path(__file__).with_name("compare.sql").read_text(encoding="utf-8")


def profile(db, name, snapshot):
    row = db.execute(f"""
        SELECT count(*), sum(amount::DECIMAL(18,2)),
               count(*)-count(event_id), count(*)-count(occurred_at),
               count(*)-count(category), count(*)-count(amount)
        FROM {name}
    """).fetchone()
    return {
        "sha256": snapshot.fingerprint,
        "rows": row[0],
        "total": str(row[1]) if row[1] is not None else None,
        "nulls": dict(zip(COLUMNS, row[2:], strict=True)),
    }


def investigate(counts, delta, checks):
    facts = [f"{kind.replace('_', ' ').title()}: {n}" for kind, n in counts.items()]
    facts.extend(f"Failed check: {name}" for name, passed in checks.items() if not passed)
    facts.append(
        f"Net change in known amounts (USD): {delta}"
        if delta is not None
        else "No comparable sum of known amounts"
    )
    hypothesis = None
    action = "Confirm the extract windows and review the field mapping before sign-off."
    if counts.get("duplicate"):
        hypothesis = "A replay may have written an event more than once."
        action = (
            "Check job attempt IDs and the input manifest for each repeated event before a rerun."
        )
    elif counts.get("missing") or counts.get("extra"):
        hypothesis = "The extracts may cover different cutoffs."
        action = "Compare the two closing watermarks and the list of late events."
    elif counts or not all(checks.values()):
        hypothesis = "A source-to-ledger mapping may have changed."
        action = (
            "Review the mapping version, null handling and rounding policy with the billing owner."
        )
    return {"facts": facts, "hypothesis": hypothesis, "next_check": action}


def compare(source: Snapshot, target: Snapshot, tolerance="0.00", limit=25):
    rules = Rules(row_tolerance=tolerance, total_tolerance=tolerance, limit=limit, mode="exact")
    return reconcile(source, target, rules)[0]


def reconcile(source, target, rules, previous=None):
    source, target = keyed(source, rules), keyed(target, rules)
    verified, checkpoint = screen(source, target, rules.mode, previous or {})
    threshold = money(rules.row_tolerance)
    limit = rules.limit
    with database() as db:
        stage(db, source, "src")
        stage(db, target, "tgt")
        a, b = profile(db, "src", source), profile(db, "tgt", target)
        db.execute("CREATE TEMP TABLE rules AS SELECT ?::DECIMAL(18,2) AS tolerance", [threshold])
        db.execute(
            "CREATE TEMP TABLE verified AS SELECT unnest(?::VARCHAR[]) AS event_id", [verified]
        )
        db.execute(
            "CREATE TEMP TABLE required_fields AS SELECT unnest(?::VARCHAR[]) AS name",
            [rules.required],
        )
        db.execute(
            "CREATE TEMP TABLE compared_fields AS SELECT unnest(?::VARCHAR[]) AS name",
            [rules.compare],
        )
        db.execute(SQL)
        db.execute(
            """
            INSERT INTO findings
            SELECT NULL, 'null_key', 'event_id', ?, ?
            WHERE ? + ? > 0
        """,
            [a["nulls"]["event_id"], b["nulls"]["event_id"]] * 2,
        )
        counts = dict(
            db.execute("SELECT kind,count(*) FROM findings GROUP BY kind ORDER BY kind").fetchall()
        )
        keys, comparable = db.execute(
            "SELECT count(*),count(*) FILTER (left_n=1 AND right_n=1) FROM pairs"
        ).fetchone()
        affected = db.execute("SELECT count(DISTINCT event_id) FROM findings").fetchone()[0]
        samples = db.execute(
            """
            SELECT * FROM findings ORDER BY event_id NULLS FIRST, kind, field LIMIT ?
        """,
            [limit],
        ).fetchall()
    delta = None
    if a["total"] is not None and b["total"] is not None:
        delta = str(Decimal(b["total"]) - Decimal(a["total"]))
    checks = {
        "row_count": a["rows"] == b["rows"],
        "total": delta is not None
        and abs(Decimal(delta)) <= money(rules.total_tolerance)
        and not (a["nulls"]["amount"] or b["nulls"]["amount"]),
        "required": not any(profile["nulls"][col] for profile in (a, b) for col in rules.required),
        "keys": keys == comparable and not counts.get("null_key"),
        "fields": not counts.get("changed"),
    }
    return {
        "version": 1,
        "decision": "pass" if all(checks.values()) else "hold",
        "currency": "USD",
        "tolerance": str(threshold),
        "source": a,
        "target": b,
        "delta": delta,
        "checks": checks,
        "rules": rules.model_dump(),
        "screened": len(verified),
        "keys": keys + len(verified),
        "comparable": comparable + len(verified),
        "affected_keys": affected,
        "counts": counts,
        "finding_count": sum(counts.values()),
        "samples": [
            dict(zip(("id", "kind", "field", "source", "target"), row, strict=True))
            for row in samples
        ],
        "investigation": investigate(counts, delta, checks),
    }, checkpoint
