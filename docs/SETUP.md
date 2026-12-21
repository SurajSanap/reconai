# Local setup and walkthrough

Use 64-bit Python 3.12 in a new environment. Install from the repository root. Internet is needed to install dependencies. Subsequent comparisons and the local demo work offline.

```powershell
git clone https://github.com/SurajSanap/reconai.git
cd reconai
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m reconai demo
```

On Linux or macOS use `python3.12 -m venv .venv` and replace the Windows interpreter path with `.venv/bin/python`. For the remaining examples use the environment's Python. Stop the demo with Ctrl+C. Use `--port 8766` if 8765 is busy.

1. Open [the local viewer](http://127.0.0.1:8765). The initial telecom incident has 120 rows on each side and equal USD 6,649.80 totals. The key and field checks hold it.
2. Select **Duplicate**. EV-000002 appears twice on the target. Switch to **Missing** to find the displaced ID. Compare the offsetting USD 12.50 errors in **Changed**.
3. Export the JSON and inspect the file fingerprints and examples. The replay explanation is a hypothesis. The viewer cannot see job logs.
4. Select the clean control and verify all checks pass. Switch to finance and explain why the target sum is incomplete.

## Try a scheduler run

```sh
python -m reconai compare examples/telecom/source.csv examples/telecom/target.csv --limit 3
python -m reconai generate out/control --clean --format parquet
python -m reconai compare out/control/source.parquet out/control/target.parquet
python -m reconai generate out/ledger --domain finance --size 500
python -m reconai compare out/ledger/source.csv out/ledger/target.csv --tolerance 0.01
```

Expected exit statuses in order are 1, 0, 0, 0, 1. Each output directory must be new to avoid overwrites. Use `$LASTEXITCODE` in PowerShell or `$?` in a POSIX shell immediately after each command. Input errors return 2. See the [contract](API.md).
