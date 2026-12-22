"""Peak traced Python allocation and skew at the supported batch boundary."""

import json
import platform
import tracemalloc
from time import perf_counter

from reconai.contracts import Rules
from reconai.engine import reconcile
from reconai.fixtures import generate
from reconai.inputs import MAX_ROWS, csv_bytes, parse


def measure(skew):
    a, b = generate(size=MAX_ROWS)
    if skew:
        b[: MAX_ROWS // 2] = [b[0]] * (MAX_ROWS // 2)
    raw = [csv_bytes(rows) for rows in (a, b)]
    del a, b
    tracemalloc.start()
    start = perf_counter()
    first, last = (parse(content) for content in raw)
    full, _ = reconcile(first, last, Rules(mode="exact"))
    elapsed = perf_counter() - start
    _, checkpoint = reconcile(first, last, Rules())
    second = perf_counter()
    repeat, _ = reconcile(first, last, Rules(), checkpoint)
    repeat_duration = perf_counter() - second
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    for key in ("decision", "checks", "affected_keys", "counts", "keys", "comparable", "samples"):
        if repeat[key] != full[key]:
            raise ValueError("incremental divergence")
    return {
        "skew": skew,
        "rows": MAX_ROWS,
        "affected": full["affected_keys"],
        "verified_on_repeat": repeat["screened"],
        "peak_python_bytes": peak,
        "exact_with_parse_seconds": elapsed,
        "incremental_without_parse_seconds": repeat_duration,
    }


if __name__ == "__main__":
    print(
        json.dumps(
            {
                "python": platform.python_version(),
                "system": platform.system(),
                "runs": [measure(False), measure(True)],
            },
            indent=2,
        )
    )
