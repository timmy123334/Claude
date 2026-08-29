"""Basic descriptive summaries for lists of record dicts."""

from __future__ import annotations

from typing import Any

Record = dict[str, Any]


def _is_missing(value: Any) -> bool:
    return value is None or value == ""


def _is_numeric(value: Any) -> bool:
    if isinstance(value, bool):
        return False
    return isinstance(value, (int, float))


def summarize(records: list[Record]) -> dict[str, dict[str, Any]]:
    """Return per-column stats: count, missing, unique, and min/mean/max for
    columns where every non-missing value is numeric.
    """
    columns: dict[str, list[Any]] = {}
    for record in records:
        for key, value in record.items():
            columns.setdefault(key, []).append(value)

    result: dict[str, dict[str, Any]] = {}
    for column, values in columns.items():
        present = [v for v in values if not _is_missing(v)]
        stats: dict[str, Any] = {
            "count": len(values),
            "missing": len(values) - len(present),
            "unique": len({v for v in present}),
        }
        if present and all(_is_numeric(v) for v in present):
            stats["min"] = min(present)
            stats["max"] = max(present)
            stats["mean"] = sum(present) / len(present)
        result[column] = stats
    return result
