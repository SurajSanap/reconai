# Resume here

Read [progress](PROGRESS.md), inspect git status and run the [test suite](TESTING.md). Preserve the existing scheduler statuses and synthetic-only public boundary.

## Next milestone · a reusable comparison contract

1. Define a versioned JSON job with an ordered key, comparable columns, requiredness, explicit currency, closed interval and independent row and aggregate tolerances. Reject unknown fields and invalid windows. No arbitrary SQL, expressions, credentials or external paths in public requests.
2. Add an independent fixture manifest listing expected discrepancies by rule, key and field. Include late-arrival, duplicate-on-both-sides, negative amount, offset and missing-batch tests. Score detection and false positives against the manifest. Keep a holdout for later investigation evaluations.
3. Validate source and target watermarks. Demonstrate that an incremental run with a replayed boundary produces the same materialized findings as a full run. Use hashes only to screen work and verify candidate differences with exact values.
4. Profile memory and skew. Decide when to move from in-memory rows to staged partitions. Record the threshold and trade-offs in an ADR before adding Spark.

After those checks, implement read-only live adapters and durable metadata, then add job configuration and incident history. Validate isolation, role boundaries and data minimization before external integration. Revisit naming before a package release. Refresh the static site separately when its content changes.
