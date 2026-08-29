"""Type coercion and schema validation for lists of record dicts."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

Record = dict[str, Any]
Schema = dict[str, type]


@dataclass
class ValidationError:
    row: int
    column: str
    message: str

    def __str__(self) -> str:
        return f"row {self.row}, column {self.column!r}: {self.message}"


class SchemaValidationError(Exception):
    def __init__(self, errors: list[ValidationError]):
        self.errors = errors
        super().__init__("; ".join(str(e) for e in errors))


def validate_schema(
    records: list[Record],
    schema: Schema,
    required: Iterable[str] | None = None,
) -> list[ValidationError]:
    """Check each record against `schema` without mutating anything.

    Returns a list of ValidationError; empty means all records passed.
    `required` columns must be present and non-empty; other schema columns
    are only checked for type when present.
    """
    required_set = set(required) if required is not None else set(schema.keys())
    errors: list[ValidationError] = []

    for i, record in enumerate(records):
        for column in required_set:
            value = record.get(column)
            if value is None or value == "":
                errors.append(ValidationError(i, column, "missing required value"))

        for column, expected_type in schema.items():
            if column not in record:
                continue
            value = record[column]
            if value is None or value == "":
                continue
            if not isinstance(value, expected_type):
                try:
                    expected_type(value)
                except (TypeError, ValueError):
                    errors.append(
                        ValidationError(
                            i,
                            column,
                            f"expected {expected_type.__name__}, got {value!r}",
                        )
                    )
    return errors


def coerce_types(records: list[Record], schema: Schema) -> list[Record]:
    """Return new records with columns in `schema` cast to their target type.

    Raises SchemaValidationError if any value cannot be converted. Missing
    or empty values are left as-is.
    """
    errors: list[ValidationError] = []
    result: list[Record] = []

    for i, record in enumerate(records):
        new_record = dict(record)
        for column, expected_type in schema.items():
            if column not in new_record:
                continue
            value = new_record[column]
            if value is None or value == "":
                continue
            try:
                new_record[column] = expected_type(value)
            except (TypeError, ValueError):
                errors.append(
                    ValidationError(
                        i,
                        column,
                        f"cannot convert {value!r} to {expected_type.__name__}",
                    )
                )
        result.append(new_record)

    if errors:
        raise SchemaValidationError(errors)
    return result
