"""Synthetic closed day. No dependency on wall time or global random state."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from .inputs import MAX_ROWS, Row, csv_bytes, database, parse, stage

CATEGORIES = {
    "telecom": ("Voice", "Data", "SMS", "Roaming"),
    "finance": ("Credit", "Debit", "Fee", "Refund"),
}


def generate(domain="telecom", *, clean=False, size=120) -> tuple[list[Row], list[Row]]:
    if domain not in CATEGORIES or not 8 <= size <= MAX_ROWS:
        raise ValueError("expected telecom or finance and 8 to 50000 rows")
    start = datetime(2026, 3, 1, tzinfo=UTC)
    source = []
    for i in range(size):
        cents = 1500 + (i // 2 * 137) % 9000
        if domain == "finance" and i % 4 in (0, 3):
            cents *= -1
        source.append(
            (
                f"{'EV' if domain == 'telecom' else 'TX'}-{i + 1:06d}",
                (start + timedelta(seconds=i)).isoformat().replace("+00:00", "Z"),
                CATEGORIES[domain][i % 4],
                f"{Decimal(cents) / 100:.2f}",
            )
        )
    target = source.copy()
    if clean:
        return source, target
    if domain == "telecom":
        target[0] = target[1]  # Equal charge, different event. Count and total are unchanged.
        for i, delta in [(2, "12.50"), (3, "-12.50")]:
            target[i] = (*source[i][:3], str(Decimal(source[i][3]) + Decimal(delta)))
        target[4] = (*source[4][:2], "Data", source[4][3])
        target[5] = (source[5][0], "2026-03-01T01:00:05Z", *source[5][2:])
        target[6] = (*source[6][:2], None, source[6][3])
    else:
        target[0] = ("TX-999999", *source[0][1:])
        target[1] = (*source[1][:3], None)
        target[2] = (*source[2][:3], "16.38")
    return source, target


def export(folder: Path, domain: str, clean: bool, size: int, fmt: str):
    pair = generate(domain, clean=clean, size=size)
    folder.mkdir(parents=True, exist_ok=False)
    for label, rows in zip(("source", "target"), pair, strict=True):
        path = folder / f"{label}.{fmt}"
        raw = csv_bytes(rows)
        if fmt == "csv":
            path.write_bytes(raw)
        elif fmt == "parquet":
            with database(files=True) as db:
                stage(db, parse(raw), "src")
                db.table("src").write_parquet(str(path))
        else:
            raise ValueError("unsupported export format")
