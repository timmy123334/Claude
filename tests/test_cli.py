import csv

from datatidy.cli import main


def _write_csv(path, rows):
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def test_summarize_command(tmp_path, capsys):
    path = tmp_path / "data.csv"
    _write_csv(path, [{"age": "10"}, {"age": "20"}])

    exit_code = main(["summarize", str(path)])

    assert exit_code == 0
    out = capsys.readouterr().out
    assert "age:" in out
    assert "count: 2" in out


def test_clean_command_dedupe_writes_output(tmp_path):
    path = tmp_path / "data.csv"
    _write_csv(path, [{"id": "1", "name": "a"}, {"id": "1", "name": "b"}])
    out_path = tmp_path / "out.csv"

    exit_code = main(
        ["clean", str(path), "--dedupe", "--dedupe-keys", "id", "--output", str(out_path)]
    )

    assert exit_code == 0
    with open(out_path, newline="") as f:
        rows = list(csv.DictReader(f))
    assert rows == [{"id": "1", "name": "a"}]


def test_clean_command_drop_missing_prints_records(tmp_path, capsys):
    path = tmp_path / "data.csv"
    _write_csv(path, [{"a": "1", "b": ""}, {"a": "2", "b": "y"}])

    exit_code = main(["clean", str(path), "--drop-missing"])

    assert exit_code == 0
    out = capsys.readouterr().out
    assert "'a': '2'" in out
    assert "'a': '1'" not in out
