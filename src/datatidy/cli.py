"""Command-line interface for datatidy.

Usage:
    datatidy summarize FILE
    datatidy clean FILE [--dedupe] [--dedupe-keys k1,k2] [--drop-missing]
                         [--drop-missing-columns k1,k2] [--fill-missing VALUE]
                         [--output OUT]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .clean import dedupe, drop_missing, fill_missing
from .io import read_csv, read_json, write_csv, write_json
from .summary import summarize


def _read_any(path: Path) -> list[dict]:
    if path.suffix.lower() == ".json":
        return read_json(path)
    return read_csv(path)


def _write_any(records: list[dict], path: Path) -> None:
    if path.suffix.lower() == ".json":
        write_json(records, path)
    else:
        write_csv(records, path)


def _cmd_summarize(args: argparse.Namespace) -> int:
    records = _read_any(Path(args.file))
    stats = summarize(records)
    for column, values in stats.items():
        print(f"{column}:")
        for key, value in values.items():
            print(f"  {key}: {value}")
    return 0


def _cmd_clean(args: argparse.Namespace) -> int:
    path = Path(args.file)
    records = _read_any(path)

    if args.drop_missing:
        columns = args.drop_missing_columns.split(",") if args.drop_missing_columns else None
        records = drop_missing(records, columns=columns)

    if args.fill_missing is not None:
        records = fill_missing(records, value=args.fill_missing)

    if args.dedupe:
        keys = args.dedupe_keys.split(",") if args.dedupe_keys else None
        records = dedupe(records, keys=keys)

    if args.output:
        _write_any(records, Path(args.output))
        print(f"Wrote {len(records)} records to {args.output}")
    else:
        for record in records:
            print(record)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="datatidy")
    subparsers = parser.add_subparsers(dest="command", required=True)

    summarize_parser = subparsers.add_parser("summarize", help="Print per-column stats for a CSV/JSON file")
    summarize_parser.add_argument("file")
    summarize_parser.set_defaults(func=_cmd_summarize)

    clean_parser = subparsers.add_parser("clean", help="Clean a CSV/JSON file")
    clean_parser.add_argument("file")
    clean_parser.add_argument("--drop-missing", action="store_true", help="Drop records with missing values")
    clean_parser.add_argument("--drop-missing-columns", help="Comma-separated columns to check for --drop-missing")
    clean_parser.add_argument("--fill-missing", help="Value to fill missing entries with")
    clean_parser.add_argument("--dedupe", action="store_true", help="Remove duplicate records")
    clean_parser.add_argument("--dedupe-keys", help="Comma-separated columns that define a duplicate")
    clean_parser.add_argument("--output", "-o", help="Write result to this file instead of stdout")
    clean_parser.set_defaults(func=_cmd_clean)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
