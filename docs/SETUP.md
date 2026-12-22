# Local setup and walkthrough

Use Python 3.12 in a dedicated environment. Installation requires network access. The synthetic workspace runs offline after setup.

```powershell
git clone https://github.com/SurajSanap/reconai.git
cd reconai
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m reconai workspace
```

On Linux or macOS use `python3.12 -m venv .venv` and replace the Windows interpreter with `.venv/bin/python`. In all examples below use the virtual environment's Python. Stop with Ctrl+C. If needed supply `--port 8767`.

## Review one billing close

1. Open [the workspace](http://127.0.0.1:8766). Select billing-close and **Run comparison**. Both sides total USD 6,649.80. Inspect seven affected IDs. Filter duplicate and find EV-000002.
2. Check **Lineage** for the approved interval, key, watermarks and input fingerprints. **Investigation** separates observations and a possible replay. Query text is illustrative. No SQL is executed from the viewer.
3. Start a review, resolve it and confirm the hold remains. Replay checks the saved contract against the current inputs. The new report records whether their fingerprints still match. Export JSON.
4. Run billing-control. Inspect its pass under History and the earlier incident under Incidents. Review the audit trail in System health.
5. In Jobs, select ledger-close via Configure, enter a new name and set row tolerance to 0.01. Save and run. The one-cent discrepancy is accepted. A null amount and mismatched IDs still block release.
6. In Sources disable postings and run the job again. Verify a blocked execution. Re-enable postings. In Settings select rules and run again to compare the investigation methods.

State persists in runs/review.sqlite. Use `--state runs/another` for a separate exercise. Both **run** and **workspace** accept the same folder and optional `--catalog examples/catalog.json`. Only use trusted synthetic inputs.

## Scheduler and pipeline exercises

```sh
python -m reconai run examples/job.json
python -m reconai run examples/job.json
python -m reconai generate out/control --clean --format parquet
python -m reconai compare out/control/source.parquet out/control/target.parquet
python -m tools.billing_pipeline out/retry
python -m reconai workspace --catalog out/retry/catalog.json --state out/retry/state
```

The first two comparisons intentionally exit 1. A fresh first run screens zero keys. The repeat verifies 113 exact pairs outside the SQL join. The clean Parquet pair passes. The pipeline rates 60 calls and texts, introduces a retry in a disposable staging database, exports an extra posting and exits 1. Inspect daily-billing in History. Run `python -m tools.billing_pipeline out/clean --clean` to remove the fault in a new folder. Generated directories must be new.

Check `$LASTEXITCODE` in PowerShell or `$?` on a POSIX shell. Preserve input files and block release on any error. For the original fixed four-scenario viewer run `python -m reconai demo` on port 8765.

## Practice safe retries

Use a fresh state directory for this exercise. Repeating the same request returns the same hold. A replay uses a different key.

```sh
python -m reconai run examples/job.json --state runs/retry-demo --request-id close-001
python -m reconai run examples/job.json --state runs/retry-demo --request-id close-001
python -m reconai replay 1 --state runs/retry-demo --request-id verify-001
python -m reconai workspace --state runs/retry-demo
```

All three comparisons return exit 1 because the inputs remain faulty. History shows two runs. Select the replay to inspect **Changes**. For an example with a corrected export choose **Compare replay** in the [public preview](https://surajsanap.github.io/reconai/).
