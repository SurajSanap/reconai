# ADR 0002 · Single-operator reconciliation

Accepted for 1.0. The operator needs reproducible decisions, a review trail and bounded read access. The public visitor needs only a safe demonstration.

## Snapshot ownership and incrementality

Require a closed [start, end) interval and explicit operator watermarks. Validate every timestamp. Preserve the full previous successful comparison's exact-pair checkpoint for the same job specification. On rerun, count all IDs, recompute profiles and rejoin ambiguous, missing, changed or previously failed keys. Skip the field join for a hash candidate only after checking exact canonical tuple equality. This still scans both snapshots. A high-watermark-only filter could miss a late correction or deletion. Replay bypasses the checkpoint. The operator still owns upstream cutoff consistency.

At 50k rows per side the [observed peak](../release/scale.json) was under 50 MB of Python allocations on both workloads. Native memory is additional. Keep the 8 MiB and 50k caps. Reassess partitioning before raising either cap or when a measured run exceeds the five-second pilot target. Large data may require stable partition keys and a global duplicate check. Spark and Delta are outside the tested envelope.

## Delivery and state

FastAPI validates a small set of routes, and SQLite commits a run with its audit record. One writer simplifies recovery. Long reads can block other writes. A shared deployment would need authentication, tenant isolation, a queue and independent worker limits. Keep the bundled browser client small with no package build at runtime. The public build reads four precomputed examples and contains no credentials or operator API.

## Investigation

A deterministic rule set is the baseline. An offline multinomial Naive Bayes classifier scores a handful of synthetic labeled signals. A playbook lookup returns a bounded hypothesis, business impact and illustrative SQL. Optional Ollama chooses a label under a [JSON schema](https://docs.ollama.com/capabilities/structured-outputs). It cannot create executable content. Reference checks and holdout results do not justify a vector database, automated tool execution or a claim of measured superiority.

## Dependencies

Original code is MIT. Review the upstream licenses for [DuckDB](https://github.com/duckdb/duckdb/blob/main/LICENSE), [FastAPI](https://github.com/fastapi/fastapi/blob/master/LICENSE), [Pydantic](https://github.com/pydantic/pydantic/blob/main/LICENSE), [Uvicorn](https://github.com/encode/uvicorn/blob/master/LICENSE.md) and optional [Psycopg](https://github.com/psycopg/psycopg/blob/master/LICENSE.txt). The optional PostgreSQL client is separately installed and governed by its own LGPL terms. The release distributes source. No upstream package or model is relicensed.
