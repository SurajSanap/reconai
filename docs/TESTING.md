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
