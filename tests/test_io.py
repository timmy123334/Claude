import json

from datatidy.io import read_csv, read_json, write_csv, write_json


def test_csv_roundtrip(tmp_path):
    records = [{"a": "1", "b": "x"}, {"a": "2", "b": "y"}]
    path = tmp_path / "data.csv"
    write_csv(records, path)
    assert read_csv(path) == records


def test_write_csv_empty(tmp_path):
    path = tmp_path / "empty.csv"
    write_csv([], path)
    assert path.read_text() == ""


def test_json_roundtrip(tmp_path):
    records = [{"a": 1, "b": "x"}, {"a": 2, "b": "y"}]
    path = tmp_path / "data.json"
    write_json(records, path)
    assert read_json(path) == records


def test_read_json_rejects_non_list(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"a": 1}))
    try:
        read_json(path)
        assert False, "expected ValueError"
    except ValueError:
        pass
