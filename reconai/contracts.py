"""Versioned, fail-closed billing rules. Only the operator can register endpoints."""

import hashlib
import json
from collections import Counter
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .inputs import COLUMNS, Snapshot, money, normalize

FieldName = Literal["event_id", "category", "occurred_at", "amount"]
DAY = "2026-03-01T00:00:00Z"
END = "2026-03-02T00:00:00Z"
NAME = r"^[a-z][a-z0-9_-]{0,39}$"


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, validate_default=True)


def instant(value):
    stamp = normalize(("t", value, None, None), 1)[1]
    if not stamp:
        raise ValueError("missing timestamp")
    return stamp


def ordered(value):
    # Canonical UTC with fixed width so fractional seconds sort correctly.
    return value.rstrip("Z").ljust(26, "0") if "." in value else value[:-1] + ".000000"


class Window(Strict):
    start: str = DAY
    end: str = END

    @field_validator("start", "end")
    @classmethod
    def utc(cls, v):
        return instant(v)

    @model_validator(mode="after")
    def valid(self):
        if ordered(self.start) >= ordered(self.end):
            raise ValueError("window start must precede end")
        return self


class Rules(Strict):
    key: list[Literal["event_id", "category", "occurred_at"]] = ["event_id"]
    compare: list[Literal["category", "occurred_at", "amount"]] = [
        "occurred_at",
        "category",
        "amount",
    ]
    required: list[FieldName] = list(COLUMNS)
    row_tolerance: str = "0.00"
    total_tolerance: str = "0.00"
    mode: Literal["exact", "hash", "incremental"] = "incremental"
    limit: int = Field(default=25, ge=1, le=100)

    @field_validator("row_tolerance", "total_tolerance")
    @classmethod
    def cents(cls, v):
        if money(v) < 0:
            raise ValueError("negative tolerance")
        return str(money(v))

    @model_validator(mode="after")
    def valid(self):
        if any(
            len(fields) != len(set(fields)) for fields in (self.key, self.compare, self.required)
        ):
            raise ValueError("repeated column")
        if "event_id" not in self.key or not set(self.key) <= set(self.required):
            raise ValueError("key must include event_id and be required")
        if not {"occurred_at", "amount"} <= set(self.required) or "amount" not in self.compare:
            raise ValueError("timestamp and amount required, amount must be compared")
        if set(self.key) & set(self.compare):
            raise ValueError("key and value fields must be distinct")
        return self


class Job(Strict):
    version: Literal[1] = 1
    name: str = Field(pattern=NAME)
    source: str = Field(pattern=NAME)
    target: str = Field(pattern=NAME)
    currency: Literal["USD"] = "USD"
    window: Window = Window()
    rules: Rules = Rules()

    @field_validator("version", mode="before")
    @classmethod
    def check_type(cls, v):
        if type(v) is not int:
            raise ValueError("integer version required")
        return v

    @model_validator(mode="after")
    def distinct(self):
        if self.source == self.target:
            raise ValueError("choose different source and target")
        return self


def validate_window(snapshot, window):
    start, end = ordered(window.start), ordered(window.end)
    if any(not row[1] or not start <= ordered(row[1]) < end for row in snapshot.rows):
        raise ValueError("record outside closed window or missing event time")


def keyed(snapshot: Snapshot, rules: Rules):
    if rules.key == ["event_id"]:
        return snapshot
    indices = [COLUMNS.index(k) for k in rules.key]
    result = []
    for row in snapshot.rows:
        values = [row[i] for i in indices]
        key = None if None in values else json.dumps(values, separators=(",", ":"))
        result.append((key, *row[1:]))
    return Snapshot(snapshot.fingerprint, result)


def digest(row):
    return hashlib.sha256(json.dumps(row, separators=(",", ":")).encode()).hexdigest()


def screen(source, target, mode, previous):
    """Cache only verified exact pairs. Recompute every exception and both profiles."""
    if mode == "exact":
        return [], {}
    counts = [Counter(r[0] for r in side.rows) for side in (source, target)]
    right = {r[0]: r for r in target.rows}
    verified = []
    checkpoint = {}
    for row in source.rows:
        key = row[0]
        if None in row or counts[0][key] != 1 or counts[1][key] != 1:
            continue
        other = right[key]
        if mode == "hash":
            candidate = digest(row) == digest(other)
        else:
            candidate = previous.get(key) == digest(row)
        # Even a colliding fingerprint cannot establish equality.
        if row == other:
            if candidate:
                verified.append(key)
            if mode == "incremental":
                checkpoint[key] = digest(row)
    return verified, checkpoint
