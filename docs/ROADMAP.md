# Roadmap and acceptance gates

See [progress](PROGRESS.md) for evidence. The presence of a file alone does not pass a gate.

| Phase | Required demonstration |
| --- | --- |
| 0 · Discovery | Source-linked alternatives and licensing, narrow opportunity, synthetic discovery record, KPIs, MVP and visual design reviewed against the brief. |
| 1 · Foundation | Isolated public Git repo, MIT, contributor and security files, install and test commands verified locally, CI observed on GitHub. |
| 2 · Inputs | Reproduce clean and broken telecom and finance exports byte-for-byte, round-trip CSV and Parquet, reject malformed data. |
| 3 · Reconciliation | Key, field, schema, aggregate, tolerance, timestamp and null tests plus reusable rules, hash verification, incremental equivalence and scale checks. |
| 4 · Backend | Versioned API with read-only Postgres and DuckDB adapters, controlled REST ingestion, persisted jobs, replay and access-boundary tests. |
| 5 · Dashboard | Browser tests for setup, sources, pipeline and lineage, results, incidents, trends, health and settings on desktop and phone. |
| 6 · Investigation | Deterministic baseline and optional grounded model with evidence references, prompt-injection tests, anomaly holdout and human-only remediation. |
| 7 · Hardening | Demonstrate resource enforcement, audit logs, telemetry, benchmark methodology, threat review, dependency and secret scans. |
| 8 · Deployment | Fresh Compose start, health and recovery smoke tests, simulated UAT, handover, safe hosting decision and rollback drill. |
| 9 · Release | Verify walkthrough, screenshots, API docs, interview notes, release checks, changelog and evidence for every claim. |
| 10 · Community | External contributor can follow setup, submit an example connector, run compatibility tests and follow triage guidance. |

## 1.0 gate review

See the [verification ledger](PROGRESS.md). Local release criteria are scoped to the synthetic single-operator exercise. A model integration test using a fake transport cannot establish live model quality. The contributor exercise has been tested locally. Independent adoption, customer acceptance, production operations and any live model claim require separate evidence.

## 1.1 · Retry safety

The acceptance gates are one committed run for a repeated ID, recovery after restart, conflict detection, preservation of original holds and no per-key conclusions from truncated comparisons. See the [operating guide](learning/04-retries.md).
