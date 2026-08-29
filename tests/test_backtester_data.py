import pytest

from backtester.data import load_csv


def test_load_csv_normalizes_columns_and_indexes_by_date(tmp_path):
    path = tmp_path / "prices.csv"
    path.write_text("Date,Open,High,Low,Close,Volume\n2020-01-02,10,11,9,10.5,100\n2020-01-01,9,10,8,9.5,90\n")

    df = load_csv(path)

    assert list(df.columns) == ["open", "high", "low", "close", "volume"]
    assert list(df.index.strftime("%Y-%m-%d")) == ["2020-01-01", "2020-01-02"]  # sorted ascending


def test_load_csv_missing_required_column_raises(tmp_path):
    path = tmp_path / "prices.csv"
    path.write_text("Date,Open,High,Close\n2020-01-01,10,11,10.5\n")

    with pytest.raises(ValueError):
        load_csv(path)
