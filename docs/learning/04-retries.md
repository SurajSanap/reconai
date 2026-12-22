# Learning journal · retry or replay?

An overnight scheduler stops hearing from ReconAI after submitting a close. The job may have finished. A retry asks for the outcome of the original submission. A replay asks a new question about the current snapshots.

| Operator intent | Action | Result |
| --- | --- | --- |
| Recover after losing a response | Use Find result in the same tab or GET the receipt with the original key | No comparison or new incident |
| Safely repeat a submission | Use the same job, request ID and ledger | One committed report, same ID |
| Check corrected records | Replay the prior run with a fresh request ID | New report and explicit change summary |
| Reuse an ID with different rules | Inspect the conflict and allocate a new ID for the revised job | No silent overwrite |

Begin with the [CLI exercise](../SETUP.md#practice-safe-retries). Read [store.py](../../reconai/store.py) to see why the receipt check happens inside BEGIN IMMEDIATE, then inspect [replay.py](../../reconai/replay.py) to see which findings can be compared. The browser controller in [app.js](../../reconai/workspace/app.js) saves a random request ID before sending a mutation. A refresh in the same tab retains the ID. Closing the tab or dismissing recovery may lose it. Check History before starting another run.

In the public rehearsal, open **Compare replay** and inspect the original report. The dollar total is unchanged both times. The source fingerprint matches, the target fingerprint differs and the three previously failing checks now pass. The correction exists only in the synthetic build. No operator record is modified.

**Exercise.** Lower the example limit to one in a copy of the contract. Run it against the incident and replay. Explain why the number of affected keys can be compared but an individual key cannot be declared fixed from a missing sample.

**Interview prompt.** What happens if a process crashes before commit, after commit or after a backup restore? Trace the four-writer test, injected rollback and dropped-response browser test. State exactly where the at-most-once guarantee ends.
