import math

import pandas as pd

from backtester.engine import BacktestResult, Trade
from backtester.metrics import compute_metrics


def test_metrics_on_steady_growth():
    dates = pd.date_range("2020-01-01", periods=252, freq="D")
    equity = pd.Series([1000 * (1.0004**i) for i in range(252)], index=dates)
    result = BacktestResult(equity_curve=equity, trades=[])

    metrics = compute_metrics(result, initial_cash=1000.0)

    assert metrics["total_return"] > 0
    assert metrics["max_drawdown"] == 0  # monotonically increasing, no drawdown
    assert metrics["num_trades"] == 0
    assert math.isnan(metrics["win_rate"])


def test_metrics_max_drawdown_and_win_rate():
    dates = pd.date_range("2020-01-01", periods=4, freq="D")
    equity = pd.Series([1000, 1200, 900, 1100], index=dates)
    trades = [
        Trade("d0", "d1", 100, 120, 10, pnl=200.0, return_pct=0.2),
        Trade("d1", "d2", 120, 90, 10, pnl=-300.0, return_pct=-0.25),
    ]
    result = BacktestResult(equity_curve=equity, trades=trades)

    metrics = compute_metrics(result, initial_cash=1000.0)

    assert round(metrics["max_drawdown"], 4) == round((900 - 1200) / 1200, 4)
    assert metrics["win_rate"] == 0.5
    assert metrics["num_trades"] == 2
