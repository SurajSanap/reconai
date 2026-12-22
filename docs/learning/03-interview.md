# FDE interview practice

## Two-minute demonstration

Explain the invoice release decision and show equal counts and totals. Find the missing ID and replay candidate. Explain why the offsetting amount differences matter despite zero net movement. Open the lineage panel, distinguish job window from execution time, and check the evidence reference for duplicates. Review the hypothesis. Stop before remediation and explain what evidence the billing controller would require.

| Question | Evidence to discuss |
| --- | --- |
| Why did the sum pass? | Two opposite amounts cancel. Replacing equal-priced events preserves totals and volume. |
| Why group before joining? | A two-by-three duplicate produces six possible matches. Quarantine that key and count both sides. |
| What can incremental mode miss? | Both snapshots are rescanned to catch deletions and late changes. Missing upstream data common to both systems remains invisible. |
| How do you handle precision? | Strict USD strings, decimal arithmetic, inclusive separate tolerances and explicit offsets. No implicit rounding. |
| How do you prevent model overreach? | Pass only signals, accept a closed set of labels and use reviewed templates. Evidence and business approval remain independent. |
| Why one process? | Local bounds fit the measured pilot. Distributed execution requires different concurrency, secrets, partition and retry controls. |
| What would block rollout? | Missing snapshot guarantees, unsupported scale, authorization gaps, untested recovery or absent stakeholder sign-off. |

## Evidence-based résumé examples

Use only if you can demonstrate the implementation. Describe the work as an open-source synthetic exercise and explain your own contribution and development tooling.

- Built a Python, DuckDB and FastAPI reconciliation workspace with versioned validation rules, persistent incident review and read-only data adapters.
- Evaluated reconciliation against 11 injected discrepancies and 240 clean keys in synthetic telecom and financial batches, detecting all labeled cases with zero false flags on those controls.
- Tested recovery of an open incident across a Docker Compose restart and exercised mobile and desktop workflows in Playwright.

Avoid claims of real customer deployments, prevented revenue loss, investigation-time savings or LLM accuracy.
