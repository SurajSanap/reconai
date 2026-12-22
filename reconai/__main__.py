"""Run via python -m reconai from the project root."""

import argparse
import csv
import json
import sqlite3
import sys
from pathlib import Path

import duckdb

from .engine import compare
from .fixtures import CATEGORIES, export
from .inputs import load


def main(argv=None):
    cli = argparse.ArgumentParser(prog="reconai")
    commands = cli.add_subparsers(dest="command", required=True)
    gen = commands.add_parser("generate", help="write a synthetic pair to a new directory")
    gen.add_argument("directory", type=Path)
    gen.add_argument("--domain", choices=CATEGORIES, default="telecom")
    gen.add_argument("--clean", action="store_true")
    gen.add_argument("--size", type=int, default=120)
    gen.add_argument("--format", choices=("csv", "parquet"), default="csv")
    diff = commands.add_parser("compare", help="compare two trusted local exports")
    diff.add_argument("source", type=Path)
    diff.add_argument("target", type=Path)
    diff.add_argument(
        "--tolerance", default="0.00", help="absolute USD tolerance on each row and total"
    )
    diff.add_argument("--limit", type=int, default=25, help="number of examples (1-100)")
    serve = commands.add_parser("demo", help="serve the synthetic review workspace")
    serve.add_argument("--port", type=int, default=8765)
    serve.add_argument(
        "--container", action="store_true", help="listen on all container interfaces"
    )
    workspace = commands.add_parser("workspace", help="run the local operator application")
    workspace.add_argument("--port", type=int, default=8766)
    workspace.add_argument("--container", action="store_true")
    batch = commands.add_parser("run", help="save and execute a JSON job")
    batch.add_argument("job", type=Path)
    replay = commands.add_parser("replay", help="recheck a saved run against current snapshots")
    replay.add_argument("run_id", type=int)
    for command in (batch, replay):
        command.add_argument(
            "--request-id", help="reuse this identifier to recover a committed request"
        )
    for command in (workspace, batch, replay):
        command.add_argument("--catalog", type=Path)
        command.add_argument("--state", type=Path, default=Path("runs"))
    args = cli.parse_args(argv)
    try:
        if args.command == "generate":
            export(args.directory, args.domain, args.clean, args.size, args.format)
        elif args.command == "compare":
            report = compare(load(args.source), load(args.target), args.tolerance, args.limit)
            print(json.dumps(report, indent=2))
            return 0 if report["decision"] == "pass" else 1
        elif args.command in ("workspace", "run", "replay"):
            from .connectors import catalog
            from .contracts import Job
            from .store import Store

            store = Store(args.state, catalog(args.catalog))
            if args.command == "run":
                job = Job.model_validate_json(args.job.read_bytes())
                result = store.execute(job.name, submitted=job, request_id=args.request_id)
            elif args.command == "replay":
                original = store.get(args.run_id)
                result = store.execute(
                    original["job"]["name"], original, request_id=args.request_id
                )
            if args.command in ("replay", "run"):
                print(json.dumps(result, indent=2))
                return {"pass": 0, "hold": 1, "error": 2}[result["decision"]]
            import uvicorn

            from .api import application

            if not 1 <= args.port <= 65535:
                raise ValueError("invalid port")
            uvicorn.run(
                application(store),
                host="0.0.0.0" if args.container else "127.0.0.1",
                port=args.port,
                limit_concurrency=32,
                timeout_keep_alive=5,
                access_log=False,
                proxy_headers=False,
            )
        else:
            from .demo import server

            if not 1 <= args.port <= 65535:
                raise ValueError("expected a port from 1 to 65535")
            with server(args.port, args.container) as httpd:
                print(f"Synthetic demo at http://127.0.0.1:{args.port}", flush=True)
                httpd.serve_forever()
    except (OSError, ValueError, csv.Error, duckdb.Error, sqlite3.Error, OverflowError) as exc:
        detail = type(exc).__name__ if args.command in ("workspace", "run", "replay") else str(exc)
        print(f"Cannot complete {args.command}: {detail}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
