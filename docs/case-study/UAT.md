# Northstar Mobile · simulated acceptance and handover

This is a scripted rehearsal. No customer supplied data, feedback, sign-off or measured time savings.

| Acceptance task | Evidence | Disposition |
| --- | --- | --- |
| A controller challenges a zero-delta approval | Default incident shows 7 affected IDs while both totals match | Hold |
| Engineer investigates a repeated posting | The rated usage pipeline emits one duplicate and a retry code | Check attempts before regenerating |
| Engineer cannot access an input | Disable a source, attempt the run and inspect error history | Block release |
| Support closes a review | Browser tests move through reviewing and resolved, then replay | Original decision remains immutable |
| Restore after restart | CI submits a known hold, restarts workspace, reads the same ID | Verify state before resuming |
| Validate a corrected control | Both clean fixtures with 120 keys pass | Eligible for operator review |

## Simulated feedback

The controller needs a separate aggregate cap because acceptable cents can accumulate. An operator needs to see the exact rules that ran even after an edit. Support needs explicit next steps on a failed connection. These are design assumptions reflected in the tolerance test, frozen specs and blocked-run reports. Confirm each in an actual workshop before a customer pilot.

## Handover rehearsal

Engineering owns adapter access and retries. Billing owns final release. Support owns queue review and escalation. At shift start inspect health, the latest window, outstanding errors and run durations. Compare anomaly signals to late-arrival logs. Preserve the report before changing a rule. On a missing report or incompatible schema, fall back to manual review. Use the [recovery drill](../DEPLOYMENT.md). Log a fresh decision after correction.

Before production, obtain an approved data handling model, validate two independent billing cycles in shadow mode and time investigations against the existing checklist. Track human approval, false holds and missed incidents. None of those external trials have been conducted.

## 1.1 exercise · lost response and corrected export

Assume a response disappears after commit. Recover the receipt and confirm the queue did not grow. Then inspect the public correction scenario. Run 4 holds seven affected IDs. Run 5 uses the same source and a corrected target. All seven reported findings clear and the replay passes. The original review stays open. A human still owns disposition of that incident and any billing action.
