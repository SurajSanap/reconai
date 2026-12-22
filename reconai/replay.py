"""Separate request recovery from intentional re-execution of a frozen job."""

import hashlib
import json
import re

from .contracts import Job


class RequestConflict(ValueError):
    """An earlier request claimed this key for a different operation."""


def request_digest(key):
    if key is None:
        return None
    if not isinstance(key, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,127}", key):
        raise ValueError("invalid idempotency key")
    return hashlib.sha256(key.encode("ascii")).hexdigest()


def recover(db, digest, job, parent_id):
    row = db.execute(
        """
        SELECT r.id,r.report,r.status FROM submissions s
        JOIN runs r ON r.id=s.run_id WHERE s.digest=?
    """,
        (digest,),
    ).fetchone()
    if row is None:
        return None
    saved = json.loads(row["report"])
    if saved["replay_of"] != parent_id or Job.model_validate(saved["job"]) != job:
        raise RequestConflict("Key already used for another job version or replay.")
    return {**saved, "id": row["id"], "status": row["status"], "reused": True}


def summarize(report):
    return {
        key: report.get(key)
        for key in ("decision", "affected_keys", "finding_count", "delta", "counts", "checks")
    }


def changes(before, after):
    """Report only differences established by both sets of retained evidence."""
    result = {
        "original": summarize(before),
        "current": summarize(after),
        "inputs": {},
        "coverage": "unavailable",
        "findings": [],
    }
    if "error" in (before["decision"], after["decision"]):
        return result
    result["inputs"] = {
        side: "same" if before[side]["sha256"] == after[side]["sha256"] else "changed"
        for side in ("source", "target")
    }
    if any(r["finding_count"] != len(r["samples"]) for r in (before, after)):
        result["coverage"] = "partial"
        return result
    result["coverage"] = "complete"

    def indexed(report):
        return {(item["id"], item["kind"], item["field"]): item for item in report["samples"]}

    old, new = indexed(before), indexed(after)
    for key, kind, field in dict.fromkeys([*old, *new]):
        identity = key, kind, field
        if identity not in new:
            change = "cleared"
        elif identity not in old:
            change = "new"
        elif old[identity] != new[identity]:
            change = "updated"
        else:
            change = "unchanged"
        result["findings"].append({"id": key, "kind": kind, "field": field, "change": change})
    return result
