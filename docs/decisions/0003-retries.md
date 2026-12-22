# ADR 0003 · Durable submission receipts

Accepted for the single-operator SQLite workspace.

A transport timeout is ambiguous. A blind retry could add another incident, distort history and advance a checkpoint. A key tied only to the job name would also suppress legitimate future runs. Let the caller name each logical operation.

Begin a write transaction before checking the receipt. Match the stored contract and original parent ID for a keyed retry. Reject mismatched reuse. Commit the report, audit entry and request digest together. A rollback leaves no completed receipt. The client can retrieve the original decision and the latest mutable review status without reading upstream data. The browser stores one opaque pending ID in session storage and offers a read-only lookup after interrupted delivery. Dismissing it only forgets that local pointer.

This provides at most one committed run per key within a retained database. A crash before commit can cause upstream reads to repeat. No remote writes are attempted. Restoring an older database can remove recent receipts, so reconcile against scheduler state before resubmitting. There is no coordination across copied databases. Deliberate replay always uses the frozen job and a new logical operation.
