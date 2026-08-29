"""Read and write tabular records (list of dicts) as CSV or JSON."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


Record = dict[str, Any]


def read_csv(path: str | Path) -> list[Record]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(records: list[Record], path: str | Path) -> None:
    if not records:
        Path(path).write_text("", encoding="utf-8")
        return
    fieldnames = list(records[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)


def read_json(path: str | Path) -> list[Record]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("JSON file must contain a list of records")
    return data


def write_json(records: list[Record], path: str | Path) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, default=str)
