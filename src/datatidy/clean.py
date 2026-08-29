"""Cleaning operations on lists of record dicts."""

from __future__ import annotations

from typing import Any, Iterable

Record = dict[str, Any]


def _is_missing(value: Any) -> bool:
    return value is None or value == ""


def drop_missing(
    records: list[Record],
    columns: Iterable[str] | None = None,
    how: str = "any",
) -> list[Record]:
    """Drop records with missing values.

    how="any": drop a record if any of `columns` (or all columns) is missing.
    how="all": drop a record only if all of `columns` (or all columns) are missing.
    """
    if how not in ("any", "all"):
        raise ValueError("how must be 'any' or 'all'")

    result = []
    for record in records:
        keys = columns if columns is not None else record.keys()
        missing_flags = [_is_missing(record.get(key)) for key in keys]
        if how == "any":
            drop = any(missing_flags)
        else:
            drop = all(missing_flags)
        if not drop:
            result.append(record)
    return result


def fill_missing(
    records: list[Record],
    value: Any,
    columns: Iterable[str] | None = None,
) -> list[Record]:
    """Return new records with missing values replaced by `value`."""
    result = []
    for record in records:
        new_record = dict(record)
        keys = columns if columns is not None else record.keys()
        for key in keys:
            if _is_missing(new_record.get(key)):
                new_record[key] = value
        result.append(new_record)
    return result


def dedupe(records: list[Record], keys: Iterable[str] | None = None) -> list[Record]:
    """Remove duplicate records, keeping the first occurrence.

    If `keys` is given, records are considered duplicates when they match on
    those keys; otherwise the whole record is compared.
    """
    seen = set()
    result = []
    for record in records:
        if keys is not None:
            identity = tuple(record.get(key) for key in keys)
        else:
            identity = tuple(sorted(record.items()))
        if identity not in seen:
            seen.add(identity)
            result.append(record)
    return result
