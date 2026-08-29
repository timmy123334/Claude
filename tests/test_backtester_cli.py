import pandas as pd

from backtester.cli import main


def _write_prices(path, closes):
    dates = pd.date_range("2020-01-01", periods=len(closes), freq="D")
    lines = ["Date,Open,High,Low,Close,Volume"]
    for date, c in zip(dates, closes):
        lines.append(f"{date.strftime('%Y-%m-%d')},{c},{c},{c},{c},1000")
    path.write_text("\n".join(lines))


def test_run_sma_prints_metrics(tmp_path, capsys):
    path = tmp_path / "prices.csv"
    _write_prices(path, [100 - i * 0.5 for i in range(20)] + [90 + i for i in range(20)])

    exit_code = main(["run", str(path), "--strategy", "sma", "--fast", "3", "--slow", "10"])

    assert exit_code == 0
    out = capsys.readouterr().out
    assert "Strategy: sma" in out
    assert "final_value" in out


def test_run_requires_exactly_one_data_source(tmp_path):
    path = tmp_path / "prices.csv"
    _write_prices(path, [100, 101, 102])

    try:
        main(["run", str(path), "--symbol", "AAPL", "--strategy", "sma"])
        assert False, "expected ValueError"
    except ValueError:
        pass

    try:
        main(["run", "--strategy", "sma"])
        assert False, "expected ValueError"
    except ValueError:
        pass
