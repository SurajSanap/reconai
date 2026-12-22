"""Operator-owned catalog. HTTP clients select aliases only."""

import http.client
import json
import os
import re
import threading
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

import duckdb
from pydantic import Field, model_validator

from .contracts import NAME, Strict, Window, instant, ordered, validate_window
from .fixtures import generate
from .inputs import COLUMNS, MAX_BYTES, MAX_ROWS, Snapshot, csv_bytes, load, parse

IDENT = r"^[a-z][a-z0-9_]{0,62}$"


class Source(Strict):
    kind: Literal["csv", "parquet", "duckdb", "postgres", "rest", "fixture"]
    window: Window = Window()
    watermark: str = "2026-03-02T00:00:00Z"
    currency: Literal["USD"] = "USD"
    location: str = ""
    table: str = Field(default="events", pattern=IDENT)
    pipeline_log: str = ""
    enabled: bool = True

    @model_validator(mode="after")
    def validate_source(self):
        self.watermark = instant(self.watermark)
        if ordered(self.watermark) < ordered(self.window.end):
            raise ValueError("snapshot is not closed")
        if not self.location:
            raise ValueError("missing source location")
        if self.kind in ("postgres", "rest") and not re.fullmatch(
            r"RECONAI_[A-Z0-9_]+", self.location
        ):
            raise ValueError("expected an environment variable name")
        if self.kind in ("csv", "parquet") and not self.location.lower().endswith("." + self.kind):
            raise ValueError("unexpected extension")
        return self

    def public(self):
        return self.model_dump(exclude={"location", "table", "pipeline_log"})

    def events(self):
        if not self.pipeline_log:
            return []
        with Path(self.pipeline_log).open("rb") as stream:
            raw = stream.read(16385)
        if len(raw) > 16384:
            raise ValueError("oversized log")
        # Only typed signal codes reach the investigator. Discard all free text.
        codes = {"retry", "late_arrival", "mapping_change", "partial_export"}
        return sorted({line for line in raw.decode().splitlines() if line in codes})


def catalog(path=None):
    sources = {}
    for name, fixture in [
        ("rated-events", "telecom/source"),
        ("billing-ledger", "telecom/target"),
        ("billing-control", "telecom/control"),
        ("journal", "finance/source"),
        ("postings", "finance/target"),
        ("finance-control", "finance/control"),
    ]:
        sources[name] = Source(kind="fixture", location=fixture)
    if path:
        extra = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(extra, dict) or len(extra) > 32:
            raise ValueError("invalid source catalog")
        for name, item in extra.items():
            if (
                name in sources
                or not re.fullmatch(NAME, name)
                or not isinstance(item, dict)
                or "window" not in item
                or "watermark" not in item
                or "currency" not in item
                or item.get("kind") == "fixture"
            ):
                raise ValueError(
                    "expected a unique alias and explicit window, watermark and currency"
                )
            sources[name] = Source.model_validate(item)
    return sources


def records(rows):
    batch = []
    size = 0
    for row in rows:
        if len(batch) >= MAX_ROWS:
            raise ValueError("too many records")
        if len(row) != 4 or any(
            v is not None and (not isinstance(v, str) or len(v) > 128) for v in row
        ):
            raise ValueError("expected four text fields")
        size += sum(len(v or "") for v in row)
        if size > MAX_BYTES:
            raise ValueError("too much data")
        batch.append(row)
    return parse(csv_bytes(batch))


def fixture(config):
    domain, side = config.location.split("/")
    source, target = generate(domain)
    return parse(csv_bytes(target if side == "target" else source))


def duck(config):
    with duckdb.connect(
        config.location,
        read_only=True,
        config={
            "threads": 2,
            "memory_limit": "256MB",
            "enable_external_access": False,
            "autoinstall_known_extensions": False,
            "autoload_known_extensions": False,
            "max_temp_directory_size": "0B",
        },
    ) as db:
        timer = threading.Timer(5, db.interrupt)
        timer.start()
        try:
            if not db.execute(
                "SELECT 1 FROM information_schema.tables WHERE table_schema='main' AND table_name=? AND table_type='BASE TABLE'",
                [config.table],
            ).fetchone():
                raise ValueError("expected a base table")
            db.execute(f'SELECT * FROM main."{config.table}" LIMIT {MAX_ROWS + 1}')
            if tuple(c[0] for c in db.description) != COLUMNS or any(
                str(c[1]) != "VARCHAR" for c in db.description
            ):
                raise ValueError("incompatible DuckDB schema")
            return records(iter(db.fetchone, None))
        finally:
            timer.cancel()
            timer.join()


def postgres(config):
    import psycopg
    from psycopg import sql

    with psycopg.connect(
        os.environ[config.location],
        connect_timeout=5,
        options="-c default_transaction_read_only=on -c statement_timeout=5000 -c lock_timeout=2000 -c search_path=pg_catalog",
    ) as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        allowed = db.execute(
            """
            SELECT 1 FROM pg_class c JOIN pg_namespace n ON c.relnamespace=n.oid
            WHERE n.nspname='public' AND c.relname=%s AND c.relkind='r'
            AND NOT has_table_privilege(c.oid, 'INSERT,UPDATE,DELETE,TRUNCATE')
            AND NOT has_any_column_privilege(c.oid,'INSERT,UPDATE')
            """,
            (config.table,),
        ).fetchone()
        if not allowed:
            raise ValueError("a SELECT-only role and base table are required")
        with db.cursor(name="snapshot_stream") as cur:
            query = sql.SQL("SELECT * FROM ONLY public.{} LIMIT %s").format(
                sql.Identifier(config.table)
            )
            cur.execute(query, (MAX_ROWS + 1,))
            cur.itersize = 256
            if tuple(c.name for c in cur.description) != COLUMNS or any(
                c.type_code not in (25, 1043) for c in cur.description
            ):
                raise ValueError("incompatible PostgreSQL schema")
            return records(cur)


def rest(config):
    # Operators approve a complete URL via environment. No redirects, proxies or URL parameters from clients.
    url = urlsplit(os.environ[config.location])
    if not url.hostname or url.username is not None or url.fragment or url.query:
        raise ValueError("invalid approved endpoint")
    if url.scheme == "https":
        transport = http.client.HTTPSConnection
    elif url.scheme == "http" and url.hostname in {"127.0.0.1", "::1"}:
        transport = http.client.HTTPConnection
    else:
        raise ValueError("use HTTPS")
    conn = transport(url.hostname, url.port, timeout=5)
    try:
        conn.request("GET", url.path or "/", headers={"Accept": "application/json"})
        with conn.getresponse() as response:
            if response.status != 200 or response.headers.get_content_type() != "application/json":
                raise ValueError("expected JSON without redirects")
            raw = response.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError("response too large")
            data = json.loads(raw)
            if not isinstance(data, list) or any(
                not isinstance(item, dict) or set(item) != set(COLUMNS) for item in data
            ):
                raise ValueError("invalid REST records")
            return records(tuple(item[col] for col in COLUMNS) for item in data)
    finally:
        conn.close()


READERS = {
    "fixture": fixture,
    "duckdb": duck,
    "postgres": postgres,
    "rest": rest,
    "csv": lambda c: load(Path(c.location)),
    "parquet": lambda c: load(Path(c.location)),
}


def read(config: Source, job) -> Snapshot:
    if not config.enabled or config.window != job.window or config.currency != job.currency:
        raise ValueError("disabled or incompatible snapshot")
    result = READERS[config.kind](config)
    validate_window(result, job.window)
    return result
