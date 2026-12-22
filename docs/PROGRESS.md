# Verification ledger · 22 December 2026

[Milestone 2](https://github.com/SurajSanap/reconai/milestone/2) · [Issue 3](https://github.com/SurajSanap/reconai/issues/3) · [PR 4](https://github.com/SurajSanap/reconai/pull/4) · [Linux verification](https://github.com/SurajSanap/reconai/actions/runs/50963399768) · [Public demo](https://surajsanap.github.io/reconai/)

## 1.1 update · 22 December 2026

[Milestone 3](https://github.com/SurajSanap/reconai/milestone/3) · [Issue 5](https://github.com/SurajSanap/reconai/issues/5) · [PR 6](https://github.com/SurajSanap/reconai/pull/6) · [Retry guide](learning/04-retries.md)

Added keyed run and replay submission, read-only receipt lookup, session recovery, before-and-after checks and the fifth synthetic report. The original release record follows below.

Windows passed 82 tests with the PostgreSQL integration test reserved for Linux. Four concurrent stores committed a single keyed run. An injected rollback left no receipt. A browser test discarded a committed response and recovered the original after reload. A clean source archive reproduced exit 1 twice for the same ID with a single stored run. Ruff, pip check, the development dependency audit and tracked-file secret scan passed. Screenshots cover desktop and mobile. [Linux CI](https://github.com/SurajSanap/reconai/actions/runs/50966333381) passed the PostgreSQL integration and repeated a keyed POST after the Compose restart without a second run. No change to the existing scale cap or operator trust boundary.

## Scope

ReconAI 1.0 is a local, single-operator release for synthetic migration exercises. It includes a separate static public demonstration. No claims of production readiness, actual customer interviews, live model accuracy or independent adoption.

| Phase | Verified outcome |
| --- | --- |
| 0 | [Market study](RESEARCH.md), named alternatives, prior uses, fictional customer, acceptance measures and [product plan](PRODUCT_PLAN.md). |
| 1 | Independent public repo, MIT, templates, security, dependency files and Linux CI. [First milestone](https://github.com/SurajSanap/reconai/milestone/1) delivered the original file viewer. |
| 2 | Deterministic finance and telecom controls and failures, CSV and Parquet reproduction, SQL rating pipeline with retry injection. |
| 3 | Versioned rules, closure and schema checks, exact decimals, optional hash and incremental modes. Late changes, duplicate IDs, deliberate fingerprint collisions and [50k boundary tests](release/scale.json). |
| 4 | Versioned FastAPI, SQLite history and review states. Real local files, DuckDB, controlled loopback JSON fixture and a PostgreSQL integration role in CI. |
| 5 | Chrome exercised the workspace at 1360 and 390 px, including settings, source activation, run configuration, filters, review, replay, lineage, exports and audit. The static preview also ran at both sizes. |
| 6 | Rules and local Naive Bayes selector, anomaly tests, evidence checks and [six synthetic holdouts](release/evaluation.json). Ollama protocol tested with mock responses only. |
| 7 | Host and origin restrictions, write rate, capacity boundaries, health, audit, timing, dependency audit, secret scan and [threat notes](../SECURITY.md). |
| 8 | Linux Compose health and recovery smoke passed with PostgreSQL integration in the same workflow. [Acceptance](case-study/UAT.md) is a simulation. Docker is unavailable on the Windows workstation. |
| 9 | Clean installation of direct runtime requirements from a source archive, command walkthrough, [release checklist](release/README.md), screenshots and interview notes. |
| 10 | Runnable adapter compatibility exercise and triage guidance. No external contributor has independently validated the process. |

## Run log

Windows Python 3.12.2 passed 70 tests with the PostgreSQL test skipped locally. The Linux job ran with PostgreSQL 17 and the browser suite. During review the Linux browser job detected a dropped replay click during a pending status update. Actions now disable until commit and the regression test adds response latency. Ruff, pip check, dependency audit and the source secret scan passed. The generated public JSON triggered entropy warnings on SHA-256 fields. All eight input digests were independently regenerated from the fixture bytes and matched.

A clean install reproduced the seven-key hold with exit 1 and the clean rating pipeline with exit 0. [Reproduction and measurement limits](TESTING.md) distinguish the original and release observations. The [learning journal](learning/02-workspace.md) captures design decisions and exercises. Read [next steps](NEXT_STEPS.md) before extending scope.
