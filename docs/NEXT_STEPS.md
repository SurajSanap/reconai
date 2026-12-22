# Next session

Read [progress](PROGRESS.md), [architecture](ARCHITECTURE.md), [ADRs](decisions/0002-workspace.md) and git status. Follow [setup](SETUP.md). Keep operator state out of the public build. Use [the release checklist](release/README.md) for patch releases.

## After 1.1

Review [the retry contract](learning/04-retries.md). Request receipts belong to one SQLite workspace. Restoring an older backup can lose newer receipts. Before adding automatic retries across deployments, test a failure during recovery, design receipt retention and reconcile the scheduler's external ledger. The public demo now includes five reports. Keep its synthetic-only build separate from operator state.

## Evidence needed before broadening the release

1. Run a paired exercise with actual consenting operators and unseen synthetic incidents. Measure investigation time, unsupported explanations and independent contribution setup. Do not present simulated feedback as customer research.
2. Evaluate an already available local model against the same holdout and abstention cases. No paid services or sensitive data. Preserve rules as a baseline. The six current examples do not demonstrate an advantage for the classifier.
3. Before any shared pilot, design identity, authorization, encrypted state, backup retention, distributed request coordination and isolated workers. Confirm approved manifests and currency assumptions. Do not expose the local process publicly.
4. Assess partition manifests and global duplicate handling before raising current bounds. Consider Spark and optional native warehouse adapters only with approved test environments, reproducible measurements and least-privilege roles. Keep the current deployment functional without them.
5. Review naming prior to package or trademark distribution. No name exclusivity has been established.
