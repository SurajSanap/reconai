# Product plan

[Research](RESEARCH.md) · [Pilot](case-study/README.md) · [Architecture](ARCHITECTURE.md) · [Gates](ROADMAP.md)

## Decision and users

The migration lead needs to approve or hold a batch before invoices go out. Finance needs the direction of the difference and examples. The on-call engineer needs a repeatable comparison with the same rules and extracts. All three need to know when evidence is incomplete.

## First release candidate

| Priority | Scenario | Acceptance |
| --- | --- | --- |
| P0 | Compare two trusted synthetic exports for one closed UTC window and currency | Preserve string keys, normalize offset timestamps, use exact cents, reject incompatible inputs and empty batches. |
| P0 | Prevent false approval | Distinguish missing, extra, null, duplicate and changed records even with equal totals. Report ambiguous keys once and skip their field comparison. |
| P0 | Explain a decision without credentials | Show full counts, bounded examples, contract, input fingerprints, verified facts, hypotheses and human-owned next steps. Emit machine-readable output and scheduler status. |
| P0 | Reproduce locally | Versioned generator, tests, synthetic-only demo, clean install and Compose smoke test. |
| P1 | Review repeat runs | Read-only Postgres and DuckDB snapshots, persisted run metadata, filterable UI, incident state, history, export and lineage. |
| Later | Extend coverage | REST ingestion with destination policy, reusable rules, incremental watermarks, optional hash screening with exact verification, Spark, optional Snowflake and Databricks. Evaluate model-assisted triage against deterministic reports. |

## Constraints and open questions

No real subscriber data, credentials, direct production remediation, arbitrary public queries or network requirement at runtime. Original amounts are single-currency USD. A cent of drift can be accepted per row only if the finance owner specifies it. Aggregate drift gets its own check. A failed check holds the batch. An input error blocks approval too.

Before a pilot, ask who certifies snapshot alignment, how to handle rerates and late arrivals, which timestamp precision is authoritative, which fields may be shown, and which tolerances require escalation. Validate these assumptions with a real owner. Success measures and denominators live in the case study.

## 1.0 outcome

The local release covers P0 and the single-operator portion of P1. It adds operator-approved JSON feeds, incremental exact-pair screening, optional local classification, persistent history and incident review. See [evidence](PROGRESS.md). The product hypothesis remains unverified with real operators. Direct Snowflake and Databricks connections, Spark-sized workloads, shared identities and production deployment depend on evidence from a pilot.

## 1.1 · Interrupted submissions

A scheduler may lose an acknowledgement after a batch finishes. Support needs a read-only way to recover the result. After an actual correction, billing needs evidence that the source stayed the same, the target changed and the original issues cleared. These operations are separate. Request keys deduplicate submissions within one ledger. A replay gets its own identity and compares current snapshots under the frozen rules.
