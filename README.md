# ReconAI · Data reliability and reconciliation

**120 rows. USD 6,649.80 on both sides. Seven event IDs need review.**

ReconAI compares two closed exports and explains whether to hold a batch for review. The first exercise is a fictional telecom migration where a duplicated charge replaces another of the same value. Python validates the snapshots, DuckDB checks individual keys and exact amounts, and a deterministic investigation separates observations from possible causes.

**[Try the synthetic demo](https://surajsanap.github.io/reconai/)** · [Five-minute walkthrough](docs/SETUP.md) · [Mobile screenshot](docs/review-390.png) · [CI](https://github.com/SurajSanap/reconai/actions/workflows/checks.yml)

![Billing review showing equal counts and totals, seven discrepancies, five validation checks and a possible explanation](docs/review-1360.png)

## Run it

From the repository root with Python 3.12 in a virtual environment, run the following commands.

```sh
python -m pip install -r requirements.txt
python -m reconai demo
```

Open [localhost](http://127.0.0.1:8765) or use [Docker Compose](docs/DEPLOYMENT.md). Select **Duplicate** to find the replay candidate. Then switch to the clean control and export the report. No accounts or API keys are needed.

For a batch job, run `python -m reconai compare examples/telecom/source.csv examples/telecom/target.csv`. Expect exit **1** on the supplied incident, **0** for a pass, and **2** for invalid input. Inspect the JSON before making a business decision.

## Current scope

- Deterministic telecom and ledger examples, CSV and text-column Parquet, fixed four-field contract.
- Missing, extra, duplicate and null key checks, field changes, aggregate and per-row tolerances, explicit UTC offsets, input fingerprints and bounded samples.
- Local read-only viewer and a public static copy of four synthetic reports. No external connections, uploads, automated repairs or LLM calls.

Experimental. Use trusted synthetic snapshots of the same closed window, up to 50,000 rows and 8 MiB each. The operator is responsible for confirming matching cutoffs and USD currency. Live warehouse adapters, persistent history, incremental reconciliation and model evaluation are planned.

## Documentation

[CLI and HTTP contract](docs/API.md) · [Testing and benchmark](docs/TESTING.md) · [Learning journal](docs/learning/01-billing.md) · [Progress](docs/PROGRESS.md) · [Next steps](docs/NEXT_STEPS.md)

[Product plan](docs/PRODUCT_PLAN.md) · [Prior art](docs/RESEARCH.md) · [Architecture](docs/ARCHITECTURE.md) · [Case study](docs/case-study/README.md) · [Roadmap](docs/ROADMAP.md)

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT license](LICENSE) · [Working name and prior uses](docs/RESEARCH.md#name-check)
