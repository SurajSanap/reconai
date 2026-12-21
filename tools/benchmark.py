"""Run the pilot KPI protocol against a frozen pair of CSV snapshots."""

import json
import math
import platform
import statistics
import tempfile
import time
from pathlib import Path

import duckdb

from reconai.engine import compare
from reconai.fixtures import export
from reconai.inputs import load


def trial(folder):
    start = time.perf_counter()
    result = compare(load(folder / "source.csv"), load(folder / "target.csv"))
    json.dumps(result)
    seconds = time.perf_counter() - start
    if (
        result["counts"] != {"changed": 5, "duplicate": 1, "missing": 1}
        or result["decision"] != "hold"
    ):
        raise RuntimeError("unexpected report")
    return seconds


def main():
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "batch"
        export(path, "telecom", False, 10000, "csv")
        trial(path)
        times = [trial(path) for _ in range(20)]
    print(
        json.dumps(
            {
                "python": platform.python_version(),
                "os": platform.system(),
                "processor": platform.processor(),
                "duckdb": duckdb.__version__,
                "rows_per_side": 10000,
                "warmup": 1,
                "seconds": times,
                "median": statistics.median(times),
                "p95": sorted(times)[math.ceil(0.95 * len(times)) - 1],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
