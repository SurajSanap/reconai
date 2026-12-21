"""Run via python -m reconai from the project root."""

import argparse
import csv
import json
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
    args = cli.parse_args(argv)
    try:
        if args.command == "generate":
            export(args.directory, args.domain, args.clean, args.size, args.format)
        elif args.command == "compare":
            report = compare(load(args.source), load(args.target), args.tolerance, args.limit)
            print(json.dumps(report, indent=2))
            return 0 if report["decision"] == "pass" else 1
        else:
            from .demo import server

            if not 1 <= args.port <= 65535:
                raise ValueError("expected a port from 1 to 65535")
            with server(args.port, args.container) as httpd:
                print(f"Synthetic demo at http://127.0.0.1:{args.port}", flush=True)
                httpd.serve_forever()
    except (OSError, ValueError, csv.Error, duckdb.Error) as exc:
        print(f"Cannot complete {args.command}: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
