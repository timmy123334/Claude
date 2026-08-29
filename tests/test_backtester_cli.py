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


def test_portfolio_prints_metrics_and_final_weights(tmp_path, capsys):
    a = tmp_path / "AAA.csv"
    b = tmp_path / "BBB.csv"
    c = tmp_path / "CCC.csv"
    _write_prices(a, [100 * (1.01**i) for i in range(120)])
    _write_prices(b, [100 * (0.995**i) for i in range(120)])
    _write_prices(c, [100.0 for _ in range(120)])

    exit_code = main(
        [
            "portfolio",
            str(a),
            str(b),
            str(c),
            "--momentum-lookback",
            "10",
            "--vol-lookback",
            "10",
            "--regime-window",
            "20",
            "--top-k",
            "2",
            "--rebalance",
            "W",
        ]
    )

    assert exit_code == 0
    out = capsys.readouterr().out
    assert "Strategy: dispersion-rotation" in out
    assert "final_value" in out
    assert "Final target weights:" in out


def test_portfolio_requires_at_least_two_symbols(tmp_path):
    a = tmp_path / "AAA.csv"
    _write_prices(a, [100, 101, 102])

    try:
        main(["portfolio", str(a), "--top-k", "1"])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_portfolio_requires_either_files_or_symbols(tmp_path):
    a = tmp_path / "AAA.csv"
    b = tmp_path / "BBB.csv"
    _write_prices(a, [100, 101])
    _write_prices(b, [50, 51])

    try:
        main(["portfolio", str(a), str(b), "--symbols", "AAPL", "MSFT"])
        assert False, "expected ValueError"
    except ValueError:
        pass
