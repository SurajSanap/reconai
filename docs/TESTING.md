# Tests and measurement

Follow [setup](SETUP.md) with Python 3.12. Install Chrome for the browser suite. For a Playwright-managed Chromium install use the chromium channel via BROWSER_CHANNEL after installing the corresponding browser.

```sh
python -m pip install -r requirements-dev.txt
python -m pip check
python -m ruff check
python -m ruff format --check
python -m pytest -q
python -m pytest -q -m browser
python -m pip_audit -r requirements-dev.txt
detect-secrets scan
python -m tools.benchmark
```

The default run deselects the browser test. The browser run starts a disposable loopback service and checks filters, controls and exports at 1360 and 390 pixels. Set SCREENSHOTS to 1 to regenerate docs/review-*.png. Review images and the secret scanner's results object before staging. The scanner checks tracked files. Check untracked files separately. Dependency audits require network access and cannot establish absence of vulnerabilities.

## Measured local trial

The [raw results](benchmark.json) record Windows, CPU family, interpreter, DuckDB version and each interval. On Python 3.12.2 with DuckDB 2.0.1, one warmup and 20 measured runs of the 10,000-record-per-side telecom CSV scenario gave median **0.191 s** and nearest-rank p95 **0.207 s**. Each run loaded both files, computed hashes, validated, joined, checked the expected incident counts and serialized JSON. Timing ends immediately after serialization, before the verification assertion. The process and filesystem cache were warm. Fixture generation, interpreter startup, network, dashboard and customer data are excluded.

This is one development machine and one distribution. Report cold-start, memory, skew, larger partitions and version changes separately. No customer performance, savings or investigation-time claim follows from this run. The [case study](case-study/README.md) defines the other measurements still needed.

## Failure drills

- Remove the offset from a timestamp in a disposable copy. Expect exit 2 before any decision.
- Compare a source file to itself. Expect pass if the source meets the contract.
- Set the example limit to one and confirm all seven findings still count.
- Try a one-cent threshold on the finance incident. The one-cent change is tolerated. Missing data still prevents approval.

## Release verification · 1.0

Run from a clean checkout in a fresh venv. The CI workflow provisions an ephemeral PostgreSQL service. Outside CI the PostgreSQL test skips unless RECONAI_TEST_PG is configured for the isolated fixture in tests/postgres.sql. No external database is needed for other tests. The workspace browser suite covers incident transitions with delayed responses, configuration, sources, filtered history, lineage, health, settings and the public read-only build.

| Command | What it verifies | Recorded evidence |
| --- | --- | --- |
| python -m tools.evaluate | Compares (ID, kind, field) tuples to an independent manifest and checks all reported references | [11/11 findings, 0 false flags on 240 clean keys](release/evaluation.json) |
| python -m tools.benchmark | One warmup and 20 measured comparisons of 10k records per side | [Median 0.197 s and nearest-rank p95 0.211 s](release/benchmark.json) |
| python -m tools.scale | 50k rows per side with and without a single heavily repeated target key | [Full and incremental summaries and samples agreed](release/scale.json) |
| python -m pytest -q tests/test_investigation.py | Prompt boundary, mock model, anomaly holdout and rated usage pipeline | A mock tests the adapter. No live model benchmark is claimed. |

The original trial above records the prototype. The release trial was performed separately. Scale tests use tracemalloc and report Python allocations only. DuckDB native memory is excluded. The full and repeat timings cover different boundaries, so do not infer a speedup. The classifier and deterministic baseline both selected six of six expected playbooks. All 27 structured references per method matched the source report. This measures reference consistency, not expert-judged root cause accuracy. These synthetic examples do not establish effectiveness on external data.

## Retry and replay verification

Run `python -m pytest -q tests/test_replay.py` and `python -m pytest -q -m browser tests/test_browser.py`. The tests simulate rollback before receipt insertion, four concurrent clients, a stale CLI submission, invalid identifiers, a failed source, truncated examples and a browser response lost after commit. The Compose probe repeats a POST across restart and asserts that the receipt and run metrics are unchanged. Set REPLAY_SCREENSHOTS=1 to capture the public comparison at both tested widths.
