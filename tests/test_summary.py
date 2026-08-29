from datatidy.summary import summarize


def test_summarize_numeric_column():
    records = [{"age": 10}, {"age": 20}, {"age": None}]
    stats = summarize(records)["age"]
    assert stats["count"] == 3
    assert stats["missing"] == 1
    assert stats["unique"] == 2
    assert stats["min"] == 10
    assert stats["max"] == 20
    assert stats["mean"] == 15


def test_summarize_non_numeric_column_has_no_min_max():
    records = [{"name": "a"}, {"name": "b"}]
    stats = summarize(records)["name"]
    assert "min" not in stats
    assert stats["unique"] == 2


def test_summarize_all_missing():
    records = [{"x": None}, {"x": ""}]
    stats = summarize(records)["x"]
    assert stats["count"] == 2
    assert stats["missing"] == 2
    assert stats["unique"] == 0
    assert "min" not in stats
