import pandas as pd

from backtester.engine import run_backtest


def _prices(closes):
    dates = pd.date_range("2020-01-01", periods=len(closes), freq="D")
    return pd.DataFrame({"open": closes, "high": closes, "low": closes, "close": closes}, index=dates)


def test_flat_the_whole_time_keeps_cash():
    prices = _prices([100, 101, 99, 102])
    signal = pd.Series([0, 0, 0, 0], index=prices.index)

    result = run_backtest(prices, signal, initial_cash=1000.0)

    assert result.trades == []
    assert result.final_value == 1000.0
    assert (result.equity_curve == 1000.0).all()


def test_buy_and_hold_tracks_price_gain():
    prices = _prices([100, 110, 121])
    signal = pd.Series([1, 1, 1], index=prices.index)

    result = run_backtest(prices, signal, initial_cash=1000.0)

    # bought 10 shares at 100, worth 1210 by the last bar
    assert result.equity_curve.iloc[-1] == 1210.0


def test_one_round_trip_trade_records_pnl():
    prices = _prices([100, 120, 120, 90])
    signal = pd.Series([1, 1, 0, 0], index=prices.index)

    result = run_backtest(prices, signal, initial_cash=1000.0)

    assert len(result.trades) == 1
    trade = result.trades[0]
    assert trade.entry_price == 100
    assert trade.exit_price == 120
    assert trade.pnl == 200.0
    # after selling, cash sits flat regardless of price dropping to 90
    assert result.equity_curve.iloc[-1] == 1200.0


def test_commission_reduces_final_value():
    prices = _prices([100, 120, 120, 90])
    signal = pd.Series([1, 1, 0, 0], index=prices.index)

    result = run_backtest(prices, signal, initial_cash=1000.0, commission=10.0)

    assert result.equity_curve.iloc[-1] < 1200.0
