"""Single-operator run ledger. Reports, lifecycle and checkpoints commit together."""

import json
import sqlite3
import time
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Literal

from pydantic import Field

from .connectors import catalog, read
from .contracts import Job, Strict
from .engine import reconcile
from .investigator import investigate
from .replay import changes, recover, request_digest

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs(name TEXT PRIMARY KEY, spec TEXT NOT NULL, checkpoint TEXT);
CREATE TABLE IF NOT EXISTS runs(
 id INTEGER PRIMARY KEY, job TEXT NOT NULL, started TEXT DEFAULT CURRENT_TIMESTAMP,
 spec TEXT NOT NULL, decision TEXT NOT NULL, status TEXT NOT NULL, duration_ms INTEGER NOT NULL,
 affected INTEGER, rows INTEGER, report TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS by_job ON runs(job,id);
CREATE TABLE IF NOT EXISTS submissions(
    digest TEXT PRIMARY KEY, run_id INTEGER NOT NULL UNIQUE REFERENCES runs(id)
);
CREATE TABLE IF NOT EXISTS settings(name TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, at TEXT DEFAULT CURRENT_TIMESTAMP, action TEXT NOT NULL, subject TEXT NOT NULL);
"""
DEFAULTS = [
    Job(name="billing-close", source="rated-events", target="billing-ledger"),
    Job(name="billing-control", source="rated-events", target="billing-control"),
    Job(name="ledger-close", source="journal", target="postings"),
    Job(name="ledger-control", source="journal", target="finance-control"),
]


class Settings(Strict):
    investigator: Literal["rules", "offline", "ollama"] = "offline"
    history: int = Field(default=30, ge=5, le=100)


def audit(db, action, subject):
    db.execute("INSERT INTO audit(action,subject) VALUES (?,?)", (action, subject))


def setting(db, name, default):
    row = db.execute("SELECT value FROM settings WHERE name=?", (name,)).fetchone()
    return json.loads(row[0]) if row else default


def save(db, name, value):
    db.execute("INSERT OR REPLACE INTO settings VALUES (?,?)", (name, json.dumps(value)))


class Store:
    def __init__(self, folder=Path("runs"), sources=None):
        self.sources = sources if sources is not None else catalog()
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / "review.sqlite"
        with self.session() as db:
            db.executescript(SCHEMA)
            for job in DEFAULTS:
                db.execute(
                    "INSERT OR IGNORE INTO jobs(name,spec) VALUES(?,?)",
                    (job.name, job.model_dump_json()),
                )

    @contextmanager
    def session(self):
        with closing(sqlite3.connect(self.path, timeout=5)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            yield db

    def state(self):
        with self.session() as db:
            disabled = setting(db, "disabled", [])
            settings = setting(db, "preferences", Settings().model_dump())
            return {
                "jobs": [
                    json.loads(r[0]) for r in db.execute("SELECT spec FROM jobs ORDER BY rowid")
                ],
                "sources": {
                    k: {**v.public(), "active": v.enabled and k not in disabled}
                    for k, v in self.sources.items()
                },
                "runs": [
                    dict(r)
                    for r in db.execute(
                        "SELECT id,job,started,decision,status,affected,rows,duration_ms FROM runs ORDER BY id DESC LIMIT ?",
                        (settings["history"],),
                    )
                ],
                "incidents": [
                    dict(r)
                    for r in db.execute(
                        "SELECT id,job,started,decision,status FROM runs WHERE status IN ('open','reviewing') ORDER BY id DESC LIMIT 100"
                    )
                ],
                "audit": [
                    dict(r) for r in db.execute("SELECT * FROM audit ORDER BY id DESC LIMIT 30")
                ],
                "settings": settings,
                "metrics": dict(
                    db.execute("""SELECT count(*) AS runs,coalesce(sum(decision='hold'),0) AS holds,
                    coalesce(sum(decision='error'),0) AS errors,coalesce(sum(status IN ('open','reviewing')),0) AS open,
                    coalesce(round(avg(duration_ms)),0) AS mean_ms FROM runs""").fetchone()
                ),
            }

    def preferences(self, settings):
        with self.session() as db:
            save(db, "preferences", settings.model_dump())
            audit(db, "preferences", settings.investigator)

    def toggle(self, name, active):
        if name not in self.sources or not self.sources[name].enabled:
            raise ValueError("source is not registered or operator-enabled")
        with self.session() as db:
            disabled = set(setting(db, "disabled", []))
            if active:
                disabled.discard(name)
            else:
                disabled.add(name)
            save(db, "disabled", sorted(disabled))
            audit(db, "enable" if active else "disable", name)

    def put(self, job):
        with self.session() as db:
            self._save_job(db, job)

    def _save_job(self, db, job):
        for alias in (job.source, job.target):
            if alias not in self.sources or self.sources[alias].window != job.window:
                raise ValueError("unregistered alias or incompatible window")
        db.execute(
            """INSERT INTO jobs(name,spec) VALUES(?,?) ON CONFLICT(name) DO UPDATE SET
                spec=excluded.spec,checkpoint=NULL WHERE jobs.spec!=excluded.spec""",
            (job.name, job.model_dump_json()),
        )
        audit(db, "save job", job.name)

    def get(self, run_id):
        with self.session() as db:
            r = db.execute("SELECT report,status FROM runs WHERE id=?", (run_id,)).fetchone()
            if not r:
                raise ValueError("unknown run")
            return {**json.loads(r[0]), "id": run_id, "status": r[1]}

    def receipt(self, key):
        with self.session() as db:
            row = db.execute(
                "SELECT run_id FROM submissions WHERE digest=?", (request_digest(key),)
            ).fetchone()
        return self.get(row[0]) if row else None

    def transition(self, run_id, status):
        allowed = {"open": {"reviewing"}, "reviewing": {"resolved"}, "resolved": {"open"}}
        with self.session() as db:
            r = db.execute("SELECT status FROM runs WHERE id=?", (run_id,)).fetchone()
            if not r or status not in allowed.get(r[0], set()):
                raise ValueError("invalid review transition")
            db.execute("UPDATE runs SET status=? WHERE id=?", (status, run_id))
            audit(db, status, str(run_id))

    def execute(self, name, replay=None, *, request_id=None, submitted: Job | None = None):
        digest = request_digest(request_id)
        start = time.monotonic()
        with self.session() as db:
            db.execute("BEGIN IMMEDIATE")
            saved = db.execute("SELECT spec,checkpoint FROM jobs WHERE name=?", (name,)).fetchone()
            if submitted is not None:
                if name != submitted.name or replay is not None:
                    raise ValueError("inconsistent submission")
                job = submitted
            elif saved:
                job = (
                    Job.model_validate(replay["job"])
                    if replay
                    else Job.model_validate_json(saved[0])
                )
            else:
                raise ValueError("unknown job")
            if digest:
                prior_run = recover(db, digest, job, replay["id"] if replay else None)
                if prior_run:
                    return prior_run
            spec = job.model_dump_json()
            checkpoint_data = (
                saved["checkpoint"] if saved and saved["spec"] == spec and not replay else None
            )
            # CLI registration must not overwrite later edits when a request is retried.
            if submitted is not None:
                self._save_job(db, job)
            aliases = (job.source, job.target)
            disabled = setting(db, "disabled", [])
            settings = setting(db, "preferences", Settings().model_dump())
            evidence = {"job": job.model_dump(), "replay_of": replay["id"] if replay else None}
            phase = "manifest"
            try:
                if any(k in disabled for k in aliases):
                    raise ValueError("disabled source")
                configs = [self.sources[k] for k in aliases]
                evidence["lineage"] = [{"alias": k, **self.sources[k].public()} for k in aliases]
                phase = "source"
                left = read(configs[0], job)
                phase = "target"
                right = read(configs[1], job)
                phase = "comparison"
                prior = json.loads(checkpoint_data) if checkpoint_data else {}
                report, checkpoint = reconcile(left, right, job.rules, prior)
                phase = "investigation"
                events = [event for config in configs for event in config.events()]
                history = [
                    r[0]
                    for r in db.execute(
                        "SELECT rows FROM runs WHERE spec=? AND decision!='error' ORDER BY id DESC LIMIT 30",
                        (spec,),
                    )
                ]
                report["investigation"] = investigate(
                    report, events, history, settings["investigator"]
                )
                evidence.update(report)
                if replay:
                    evidence["same_inputs"] = all(
                        replay.get(side, {}).get("sha256") == report[side]["sha256"]
                        for side in ("source", "target")
                    )
                if not replay:
                    db.execute(
                        "UPDATE jobs SET checkpoint=? WHERE name=?", (json.dumps(checkpoint), name)
                    )
            except Exception as exc:
                # Driver errors can contain credentials and query details.
                evidence.update(
                    decision="error",
                    phase=phase,
                    error=type(exc).__name__,
                    action="Block release. Check the registered input, access, closure and schema.",
                )
            if replay:
                evidence["changes"] = changes(replay, evidence)
            ms = round((time.monotonic() - start) * 1000)
            evidence["duration_ms"] = ms
            status = "clear" if evidence["decision"] == "pass" else "open"
            run_id = db.execute(
                """INSERT INTO runs(job,spec,decision,status,duration_ms,affected,rows,report)
                VALUES(?,?,?,?,?,?,?,?)""",
                (
                    name,
                    spec,
                    evidence["decision"],
                    status,
                    ms,
                    evidence.get("affected_keys"),
                    evidence.get("target", {}).get("rows"),
                    json.dumps(evidence),
                ),
            ).lastrowid
            if digest:
                db.execute("INSERT INTO submissions VALUES (?,?)", (digest, run_id))
            audit(db, evidence["decision"], f"{name} #{run_id}")
            return {**evidence, "id": run_id, "status": status}
