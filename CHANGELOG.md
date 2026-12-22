# Changelog

## 1.1.0 · 22 December 2026

- Added optional idempotency keys for scheduled and API submissions. SQLite now commits receipts together with their runs, checkpoints and audit entries.
- Added the replay CLI, before-and-after evidence, interrupted-response recovery in the browser and a synthetic correction in the public demo.
- Kept the existing endpoints, unkeyed behavior and stored 1.0 reports. Opening a workspace creates the submissions table. Older reports have no receipt or replay comparison until a new keyed submission or replay is made.

## 1.0.0 · 22 December 2026

First single-operator release for trusted synthetic billing rehearsals.

- Added versioned rules, closed manifests, incremental checkpoints, hash screening and separate row and aggregate tolerances.
- Added file, DuckDB, optional PostgreSQL and approved REST readers, FastAPI, SQLite history, source controls and review states.
- Added desktop and mobile workspace, replay, lineage, incident export, offline investigation, optional local model selection and evaluation fixtures.
- Added a rated usage pipeline, measurement tools, public static preview, CI integration database and container recovery drill.
- Preserved the original compare, generate and demo commands. New fields in report JSON are additive. No migration is required from the stateless prototype.

## Prototype · 21 December 2026

Delivered the synthetic telecom and ledger examples, bounded file comparison, basic viewer and discovery materials.
