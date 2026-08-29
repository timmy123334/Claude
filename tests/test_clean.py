from datatidy.clean import dedupe, drop_missing, fill_missing


def test_drop_missing_any_default():
    records = [
        {"a": 1, "b": 2},
        {"a": None, "b": 2},
        {"a": 3, "b": ""},
    ]
    assert drop_missing(records) == [{"a": 1, "b": 2}]


def test_drop_missing_specific_columns():
    records = [
        {"a": 1, "b": None},
        {"a": None, "b": 2},
    ]
    assert drop_missing(records, columns=["a"]) == [{"a": 1, "b": None}]


def test_drop_missing_how_all():
    records = [
        {"a": None, "b": None},
        {"a": 1, "b": None},
    ]
    assert drop_missing(records, how="all") == [{"a": 1, "b": None}]


def test_fill_missing():
    records = [{"a": None, "b": 2}, {"a": 1, "b": ""}]
    result = fill_missing(records, value=0)
    assert result == [{"a": 0, "b": 2}, {"a": 1, "b": 0}]


def test_fill_missing_specific_columns():
    records = [{"a": None, "b": None}]
    result = fill_missing(records, value=0, columns=["a"])
    assert result == [{"a": 0, "b": None}]


def test_dedupe_whole_record():
    records = [{"a": 1}, {"a": 1}, {"a": 2}]
    assert dedupe(records) == [{"a": 1}, {"a": 2}]


def test_dedupe_by_keys():
    records = [
        {"id": 1, "name": "a"},
        {"id": 1, "name": "b"},
        {"id": 2, "name": "c"},
    ]
    assert dedupe(records, keys=["id"]) == [
        {"id": 1, "name": "a"},
        {"id": 2, "name": "c"},
    ]
