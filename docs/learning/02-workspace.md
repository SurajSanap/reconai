# Learning journal · shipping the workspace

## 3 · Reliable contracts

Finance needs a repeatable sign-off rule. A key defines the grain. Declaring currency, windows, requiredness and separate row and aggregate tolerances in [contracts.py](../../reconai/contracts.py) keeps policy independent of the input adapter. Python validates, then DuckDB checks profiles and pairs. Run the sample job twice. Inspect screened and affected_keys. A repeated ID is always rechecked. Exercise the collision test in test_workspace.py and explain why a hash alone cannot establish equality.

## 4–5 · Delivery to an operator

The engineer needs to distinguish a broken load from a financial discrepancy. [Connectors](../../reconai/connectors.py) enforce approved sources. [Store](../../reconai/store.py) persists a report and links each review to a run. [API](../../reconai/api.py) and [browser views](../../reconai/workspace/) expose state, evidence and controls. Follow the [walkthrough](../SETUP.md). Inspect the network request for a replay and compare its ID and input fingerprints with the original. An incident can be resolved while its original decision stays on hold.

A real CI regression illustrated why awaiting the network matters. A fast user could click Replay during a review save. The stale action was ignored. Disable actions during a pending mutation and verify the resulting status under a delayed response. Run `python -m pytest -m browser tests/test_browser.py`.

## 6 · Explain a failure responsibly

[Investigator](../../reconai/investigator.py) retrieves one vetted playbook from structured observations. The source of truth is the report. A retry is a hypothesis until independent job evidence supports it. The optional model receives no raw IDs, comments or SQL. To use an existing local Ollama installation, set RECONAI_OLLAMA_MODEL to the name of a locally installed structured-output model before starting the Python workspace, then choose ollama under Settings. The endpoint is loopback port 11434. There is no automatic model installation. Check the returned method for fallback.

Run `python -m tools.evaluate` and inspect [the holdout](../release/evaluation.json). Invent a case with a missing charge and a rate change. Ask which hypothesis the single-label classifier loses. Compare it to rules. Record unsupported claims separately from wrong prioritization.

## 7–8 · Operate and recover

Follow [deployment](../DEPLOYMENT.md) to replay a container restart. Inspect latency and error counters. Simulate a disabled target. A missing input blocks approval. The owner must investigate before issuing a fresh run. Volume uses the previous 30 comparable job runs and a median absolute deviation threshold with an absolute and relative floor. There is a five-observation warmup. Repeated replays can bias this baseline.

## 9–10 · Release and extend

Trace [the release gates](../release/README.md) to actual evidence. Run the contributor test, add a malformed synthetic row and explain how a connection failure should appear in history. Review the [interview guide](03-interview.md). A contributor test is evidence of an executable extension path. It does not prove independent adoption.
