# ReconAI · Data reliability and reconciliation

**120 rows. USD 6,649.80 on both sides. Seven event IDs need review.**

ReconAI is a single-operator workspace for rehearsing data migrations. Compare closed snapshots, explain a hold down to individual keys, follow the evidence back to each input and track an incident through review.

**[Open the public demo](https://surajsanap.github.io/reconai/)** · [Run locally](docs/SETUP.md) · [Case study](docs/case-study/README.md) · [CI](https://github.com/SurajSanap/reconai/actions/workflows/checks.yml)

![A corrected replay passes all five checks while the original seven-key hold remains on record](docs/release/replay-1360.png)

## New in 1.1 · Retry safely and compare replays

Open the [demo](https://surajsanap.github.io/reconai/) and choose **Compare replay**. Run #4 has seven affected keys. Run #5 checks the corrected target and passes. Their net deltas are identical. The comparison shows exactly which checks changed and preserves the original hold.

If a scheduler loses its response, send the **same request ID** again to recover the committed result. For a fresh comparison after a correction, use **Replay**. See the [retry guide](docs/learning/04-retries.md) and [mobile example](docs/release/replay-390.png).

## Start in five minutes

Use Python 3.12 in a virtual environment. From the repository root, run the following commands.

```sh
python -m pip install -r requirements.txt
python -m reconai workspace
```

Open [the local workspace](http://127.0.0.1:8766). Run **billing-close**, then open **Investigation**. A repeated charge replaced an equally priced event. Two amount errors also cancel out. The batch totals hide all three problems. Review the affected keys, inspect **Lineage**, and replay the run. Compare **billing-control** to see a clean decision.

Alternatively use `docker compose up --build --wait`. The [public site](https://surajsanap.github.io/reconai/) contains five precomputed synthetic reports. Job execution, source controls, incident updates and settings are available locally.

## What ships in v1.1

| Capability | Implementation |
| --- | --- |
| Inputs | CSV, text-column Parquet, read-only DuckDB and optional PostgreSQL, approved JSON feeds |
| Rules | Versioned jobs, ordered keys, null and schema validation, offset timestamps, independent USD tolerances and closure checks |
| Comparison | DuckDB full joins and exact decimals, optional hash screening or incremental rechecks with equality verification |
| Operations | FastAPI, SQLite history, replay, filters, lineage, incident states, health, audit log and JSON export |
| Investigation | Deterministic rules, offline classifier, volume anomaly flags, constrained optional Ollama selection, evidence references and human-reviewed SQL |
| Training | Synthetic usage pipeline, finance and telecom incidents, holdout tests, reproducible benchmarks and FDE exercises |

For schedulers, run `python -m reconai run examples/job.json`. Exit **0** means pass, **1** means hold, and **2** means the comparison could not complete. Block approval for any failure. The incident intentionally exits 1.

**Operating boundary.** This release uses trusted synthetic snapshots, one USD window and a four-column event model. Each input is capped at 50,000 rows and 8 MiB. Keep the workspace on loopback. No production credentials, automatic remediation or public database access. See [security](SECURITY.md) and the [release evidence](docs/PROGRESS.md) before evaluating it.

## Explore

- [Walkthrough](docs/SETUP.md) · [Connectors](docs/CONNECTORS.md) · [CLI and API](docs/API.md) · [Deployment and recovery](docs/DEPLOYMENT.md)
- [Architecture](docs/ARCHITECTURE.md) · [Technical decisions](docs/decisions/0002-workspace.md) · [Evaluation](docs/TESTING.md) · [Mobile screenshot](docs/release/overview-390.png)
- [Discovery](docs/RESEARCH.md) · [Product plan](docs/PRODUCT_PLAN.md) · [Roadmap](docs/ROADMAP.md) · [Learning journal](docs/learning/02-workspace.md) · [Interview guide](docs/learning/03-interview.md)
- [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE) · [Name and prior uses](docs/RESEARCH.md#name-check) · [Changelog](CHANGELOG.md)
