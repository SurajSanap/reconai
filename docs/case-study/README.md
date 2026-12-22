# Northstar Mobile · fictional engagement

All names, records, operating windows and goals here are invented for training.

## Discovery workshop

Billing operations exports a closed day of rated usage at 01:00 UTC. A scheduled job transforms it into ledger postings. Finance compares record count and total USD at 02:00. An engineer copies mismatches into an investigation ticket. A replay can replace a lost event with a repeated charge of the same amount. Both top-line checks still pass.

| Role | Question | Assumed answer to validate |
| --- | --- | --- |
| Controller | What would make you hold invoicing? | Any unexplained posting, invalid key or cent difference at zero tolerance. |
| Migration lead | What establishes identity? | One event ID per rated item, including leading zeros. Reversals have new IDs. |
| Operations | When is a comparison meaningful? | After both jobs close the same window. Check the upstream manifests manually in the pilot. |
| Support | What can leave the environment? | Only synthetic evidence. No subscriber identifiers or query logs. |

## Acceptance exercise

1. Run the clean telecom control. The owner should release it under the stated contract.
2. Replay the faulty batch. Predict the result from counts and dollars, then inspect keys. Identify the repeated and missing event, inspect discrepancies, and hold release.
3. Trace the replay hypothesis to a job attempt ID and manifest in the real workflow. No such logs are fabricated here. A changed value cannot establish cause.
4. Have a second operator regenerate the report and compare inputs, totals and findings. Request feedback on which evidence shortened triage. Record results before marking UAT accepted.

## KPI protocol

Proposed targets, with no observed customer results. Freeze fixture version, rule configuration, hardware and trial order. Keep a holdout set that the assistant has never seen.

| Metric | Measurement | Pilot target |
| --- | --- | --- |
| Execution | Wall time for load through report on 10k rows per side, one warmup, 20 trials | p95 below 5 s on a documented laptop |
| Detection | Correctly identified injected (rule, key, field) tuples / expected tuples | 100% on the fixed suite |
| False positives | Clean keys incorrectly flagged / clean keys, plus clean-batch false holds | Zero on controls |
| Investigation | Median time from alert to reviewer-approved next check across paired trials | Under 10 min |
| Coverage | Evaluated in-scope fields / agreed fields and compared unique keys / union of keys | All required fields, explicitly account for every skipped key |
| Explanation | Expert-supported factual claims / all factual claims, count unsupported causes separately | At least 95%, zero asserted speculative causes |

## Handover plan

After UAT, shadow the existing checklist for two billing cycles. Keep the old process as fallback. Billing owns release, engineering owns retries, and support records the run ID, rule version, redacted counts and reviewer. Monitor late inputs, false holds, run duration and volume by day. Roll back to manual review on a missing report or engine error. No customer deployment, feedback or acceptance has occurred.

## Rehearsal results

See [simulated acceptance and handover](UAT.md) and [the evaluation report](../TESTING.md). Treat the timing and detection figures as measurements of fixed synthetic batches. Human investigation time and expert accuracy remain open.
