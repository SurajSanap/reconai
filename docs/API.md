# Local interface · v1

## File contract

One trusted synthetic closed window per pair. Both sides use USD. UTF-8 CSV (optional BOM) or Parquet with four VARCHAR columns in exactly this order. The CLI accepts mixed formats. No inference, timezone defaults or rounding.

```csv
event_id,occurred_at,category,amount
0001,2026-03-01T05:30:00+05:30,Voice,15.00
```

* Keys and categories are case-sensitive. Preserve leading zeros. Empty fields and Parquet nulls denote missing values. The text NULL is literal. Reject outer whitespace, control characters and fields over 128 characters.
* Times require seconds and a known Z or numeric offset. Normalize to UTC, rejecting precision beyond six fractional digits. Money accepts a sign of minus for credits, up to 16 integer digits and up to two decimals.
* Accept 1–50,000 records and at most 8 MiB per input. The generator requires at least eight. These limits bound the exercise. They do not make compressed or untrusted uploads safe.
* All fields are required. A null on one side is a change. Two corresponding nulls are equal for comparison but fail requiredness. Null IDs are counted per side and summarized in one null_key finding. Duplicate IDs produce one duplicate finding per key. An absent counterpart may also produce a missing or extra finding. Key samples contain row counts. Only one-to-one pairs are compared by field.
* The same nonnegative absolute USD tolerance applies independently to each matched amount and to the difference of totals. The boundary is inclusive. Sum known amounts including duplicates. Any missing amount fails the total check. No usable amounts gives a null sum. Delta equals target minus source, with a null result if either sum is unavailable.

## Scheduler contract

`python -m reconai compare SOURCE TARGET [--tolerance 0.00] [--limit 25]` prints a single JSON report. Use any failure or missing report to block approval. Exit 0 means pass, 1 means a completed comparison on hold, 2 indicates a usage or input error on stderr. A report excerpt from the default incident follows.

```json
{"version":1,"decision":"hold","keys":120,"comparable":118,"affected_keys":7,"delta":"0.00","counts":{"changed":5,"duplicate":1,"missing":1}}
```

The full response includes SHA-256 over the actual bytes, row and null profiles, decision checks, currency, threshold, findings and investigation. Monetary values are strings. Counts cover every accepted record. The examples are sorted by ID, kind and field, limited to 1–100. Keys exclude null IDs. Affected keys count distinct non-null IDs with findings. A failed aggregate alone can hold a batch with zero row findings.

## Read-only local HTTP

The server constructs all four examples at startup. No external database, file picker, SQL, upload, model, state or writes. No auth or rate limiting on this loopback-only development service. Never expose the process to the internet.

| GET | Response |
| --- | --- |
| / | Review page |
| /health | JSON status ok after initialization |
| /api/reports/telecom-incident | Telecom incident report |
| /api/reports/telecom-clean | Telecom control |
| /api/reports/finance-incident | Ledger incident report |
| /api/reports/finance-clean | Ledger control |

Unknown paths and query strings return 404. Unsupported verbs return 501. A successful GET returns 200 even for a hold. Read the decision field. The static site instead uses four JSON files with a .json suffix and has no health endpoint.
