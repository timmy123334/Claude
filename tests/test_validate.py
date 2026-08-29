import pytest

from datatidy.validate import SchemaValidationError, coerce_types, validate_schema


def test_validate_schema_no_errors():
    records = [{"age": "30", "name": "Alice"}]
    errors = validate_schema(records, {"age": int, "name": str}, required=["name"])
    assert errors == []


def test_validate_schema_missing_required():
    records = [{"age": "30", "name": ""}]
    errors = validate_schema(records, {"age": int, "name": str}, required=["name"])
    assert len(errors) == 1
    assert errors[0].column == "name"


def test_validate_schema_bad_type():
    records = [{"age": "not-a-number"}]
    errors = validate_schema(records, {"age": int})
    assert len(errors) == 1
    assert errors[0].column == "age"


def test_coerce_types_success():
    records = [{"age": "30", "score": "1.5"}]
    result = coerce_types(records, {"age": int, "score": float})
    assert result == [{"age": 30, "score": 1.5}]


def test_coerce_types_leaves_missing_alone():
    records = [{"age": None, "score": ""}]
    result = coerce_types(records, {"age": int, "score": float})
    assert result == [{"age": None, "score": ""}]


def test_coerce_types_raises_on_bad_value():
    records = [{"age": "abc"}]
    with pytest.raises(SchemaValidationError) as exc_info:
        coerce_types(records, {"age": int})
    assert exc_info.value.errors[0].column == "age"
