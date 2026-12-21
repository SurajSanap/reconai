# Learning journal · from a control total to a decision

## Discovery

The controller's question is whether to release the batch. Ask for the grain, currency, cutoff, allowed transformations, exception owner and evidence required for approval. If billing has one row per usage event and finance has one row per account, the first job is agreeing on a common grain. No join fixes that mismatch.

[Research](../RESEARCH.md), the [case study](../case-study/README.md), [product plan](../PRODUCT_PLAN.md) and [architecture](../ARCHITECTURE.md) connect this conversation to design. The customer and their answers are fictional. The proposed KPI targets need validation.

## Implementation walkthrough

1. Follow EV-000001 and EV-000002 in [the generator](../../reconai/fixtures.py). Both cost USD 15. Replacing one with the other preserves both count and sum. Two other events also have equal and opposite adjustments.
2. [Input adapters](../../reconai/inputs.py) read the exact bytes they fingerprint. Python checks types and normalizes offsets. Keeping IDs as text prevents an accidental match between 001 and 1. A naive timestamp would require an assumption about the upstream zone.
3. [SQL](../../reconai/compare.sql) groups both sides before a full outer join. Given two source copies and three target copies, a direct join would create six candidate pairs. Grouping keeps one key with counts 2 and 3. The minima are used for value comparison only when each group has one record.
4. [Decision logic](../../reconai/engine.py) checks rows, totals, requiredness, keys and fields independently. Exact DECIMAL values avoid binary floating point drift. Selecting examples after counting prevents an apparently clean sample from hiding a later failure.
5. [CLI](../../reconai/__main__.py) exposes the decision to schedulers. [Demo server](../../reconai/demo.py) serves only fixed reports to [the viewer](../../reconai/web/). The deterministic triage suggests what to check. Proving a replay requires independent logs.

## Practice

Use the [walkthrough](../SETUP.md) and run [the tests](../TESTING.md). Predict which checks fail if two rows each gain one cent and the tolerance is one cent. Find the test that demonstrates the answer. Then write a test for a duplicated key that is also missing on the other side. Explain why findings and distinct affected IDs differ.

For an interview, draw the full join and explain three failure modes. A source snapshot taken earlier than a target can mimic loss. Equal and opposite monetary errors can pass a sum. Repeated IDs can multiply the join. Discuss snapshot manifests, per-key checks and duplicate quarantine, then explain the additional cost of each.

A defensible project description is “Built a local Python and DuckDB reconciliation prototype that detected seven affected event IDs in a synthetic billing migration despite equal row counts and totals.” Do not claim customer savings, production traffic or model accuracy.
