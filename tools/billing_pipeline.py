"""Rate synthetic usage, load postings and run the closed-day job."""

import argparse
import csv
import json
from pathlib import Path

from reconai.connectors import catalog
from reconai.contracts import Job
from reconai.inputs import database
from reconai.store import Store


def build(folder: Path, incident=True):
    folder.mkdir(parents=True, exist_ok=False)
    raw = folder / "usage.csv"
    with raw.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["event_id", "occurred_at", "service", "units"])
        for i in range(60):
            writer.writerow(
                [f"CALL-{i:04}", f"2026-03-01T00:00:{i:02d}Z", ["SMS", "Voice"][i % 2], 1 + i // 2]
            )
    with database(files=True) as db:
        db.read_csv(str(raw), all_varchar=True).create_view("usage_input")
        db.execute("""
            CREATE TABLE rated AS
            WITH tariff(service, cents) AS (VALUES ('SMS', 5), ('Voice', 20))
            SELECT event_id, occurred_at, service AS category,
                   ((units::INTEGER*cents)*0.01)::DECIMAL(18,2)::VARCHAR AS amount
            FROM usage_input JOIN tariff USING(service)
            ORDER BY event_id
        """)
        if db.execute("SELECT count(*) FROM rated").fetchall()[0][0] != 60:
            raise ValueError("unrated events")
        db.table("rated").write_parquet(str(folder / "rated.parquet"))
        db.execute("CREATE TABLE postings AS SELECT * FROM rated")
        if incident:
            # Controlled export failure in this disposable in-memory database only.
            db.execute("INSERT INTO postings SELECT * FROM rated WHERE event_id='CALL-0007'")
        db.table("postings").write_csv(str(folder / "postings.csv"), header=True)
    (folder / "attempts.log").write_text("retry\n" if incident else "", encoding="utf-8")
    registry = {
        "usage-rated": {"kind": "parquet", "location": str(folder / "rated.parquet")},
        "posted": {
            "kind": "csv",
            "location": str(folder / "postings.csv"),
            "pipeline_log": str(folder / "attempts.log"),
        },
    }
    for config in registry.values():
        config.update(
            currency="USD",
            window={"start": "2026-03-01T00:00:00Z", "end": "2026-03-02T00:00:00Z"},
            watermark="2026-03-02T01:00:00Z",
        )
    path = folder / "catalog.json"
    path.write_text(json.dumps(registry, indent=2), encoding="utf-8")
    job = Job(name="daily-billing", source="usage-rated", target="posted")
    (folder / "job.json").write_text(job.model_dump_json(indent=2), encoding="utf-8")
    store = Store(folder / "state", catalog(path))
    store.put(job)
    return store.execute(job.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--clean", action="store_true")
    args = parser.parse_args()
    result = build(args.folder, not args.clean)
    print(json.dumps(result, indent=2))
    raise SystemExit({"pass": 0, "hold": 1, "error": 2}[result["decision"]])
