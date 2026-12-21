"""Bounded file adapters. Both accept the same four text columns."""

import csv
import hashlib
import io
import re
import tempfile
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import duckdb

COLUMNS = ("event_id", "occurred_at", "category", "amount")
MAX_ROWS = 50_000
MAX_BYTES = 8 * 1024 * 1024
TIME = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])"
)
MONEY = re.compile(r"-?[0-9]{1,16}(?:\.[0-9]{1,2})?")
Row = tuple[str | None, str | None, str | None, str | None]


@dataclass(frozen=True)
class Snapshot:
    fingerprint: str
    rows: list[Row]


def money(value: str) -> Decimal:
    if not MONEY.fullmatch(value):
        raise ValueError("expected USD with at most 16 integer digits and two decimal places")
    return Decimal(value).quantize(Decimal("0.01"))


def normalize(row, index: int) -> Row:
    if len(row) != len(COLUMNS):
        raise ValueError(f"record {index}: expected four fields")
    if any(v and (len(v) > 128 or not v.isprintable() or v != v.strip()) for v in row):
        raise ValueError(f"record {index}: invalid whitespace, control character or field length")
    key, stamp, category, amount = (v or None for v in row)
    if stamp:
        try:
            if not TIME.fullmatch(stamp) or stamp.endswith("-00:00"):
                raise ValueError
            stamp = datetime.fromisoformat(stamp).astimezone(UTC).isoformat().replace("+00:00", "Z")
        except (ValueError, OverflowError) as exc:
            raise ValueError(
                f"record {index}: expected ISO time with known offset, up to microseconds"
            ) from exc
    if amount:
        try:
            amount = str(money(amount))
        except ValueError as exc:
            raise ValueError(f"record {index}: {exc}") from exc
    return key, stamp, category, amount


def csv_bytes(rows: list[Row]) -> bytes:
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(COLUMNS)
    writer.writerows(rows)
    return stream.getvalue().encode()


def csv_records(raw):
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if tuple(next(reader, [])) != COLUMNS:
        raise ValueError(f"schema mismatch, required {','.join(COLUMNS)} in order")
    yield from reader


def database(*, files=False):
    return duckdb.connect(
        config={
            "threads": 2,
            "memory_limit": "256MB",
            "enable_external_access": files,
            "autoinstall_known_extensions": False,
            "autoload_known_extensions": files,
            "max_temp_directory_size": "0B",
        }
    )


def parquet_records(raw):
    # Read only the bytes that were fingerprinted. No caller-supplied path or glob reaches SQL.
    with tempfile.TemporaryDirectory() as directory, database(files=True) as db:
        path = Path(directory) / "snapshot.parquet"
        path.write_bytes(raw)
        table = db.read_parquet(str(path), hive_partitioning=False)
        if tuple(table.columns) != COLUMNS or any(str(t) != "VARCHAR" for t in table.types):
            raise ValueError("schema mismatch, expected four ordered text columns")
        yield from table.limit(MAX_ROWS + 1).fetchall()


ADAPTERS = {".csv": csv_records, ".parquet": parquet_records}


def parse(raw: bytes, suffix=".csv") -> Snapshot:
    if len(raw) > MAX_BYTES:
        raise ValueError("snapshot exceeds 8 MiB")
    if suffix not in ADAPTERS:
        raise ValueError("supported formats are .csv and .parquet")
    rows = []
    for i, row in enumerate(ADAPTERS[suffix](raw), 1):
        if i > MAX_ROWS:
            raise ValueError("snapshot exceeds 50000 records")
        rows.append(normalize(row, i))
    if not rows:
        raise ValueError("empty snapshot, verify upstream job completion")
    return Snapshot(hashlib.sha256(raw).hexdigest(), rows)


def load(path: Path) -> Snapshot:
    if not path.is_file():
        raise ValueError("expected a local snapshot file")
    with path.open("rb") as stream:
        return parse(stream.read(MAX_BYTES + 1), path.suffix.lower())


def stage(db, snapshot: Snapshot, name: str):
    if name not in ("src", "tgt"):
        raise ValueError("invalid table")
    db.execute(
        f"""
        CREATE TEMP TABLE {name} AS
        SELECT unnest(?::VARCHAR[]) AS event_id,
               unnest(?::VARCHAR[]) AS occurred_at,
               unnest(?::VARCHAR[]) AS category,
               unnest(?::VARCHAR[]) AS amount
    """,
        list(zip(*snapshot.rows, strict=True)),
    )
