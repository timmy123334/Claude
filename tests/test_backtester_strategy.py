import pytest

from backtester.strategy import rsi, rsi_mean_reversion_signals, sma_crossover_signals


def test_sma_crossover_rejects_fast_ge_slow(trending_prices):
    with pytest.raises(ValueError):
        sma_crossover_signals(trending_prices, fast=50, slow=10)


def test_sma_crossover_goes_long_in_uptrend(trending_prices):
    signal = sma_crossover_signals(trending_prices, fast=5, slow=20)
    # early bars (warm-up + downtrend) should be flat
    assert signal.iloc[:20].sum() == 0
    # by the end of the uptrend the fast MA should be above the slow MA
    assert signal.iloc[-1] == 1


def test_rsi_bounded_between_0_and_100(oscillating_prices):
    values = rsi(oscillating_prices["close"], period=14).dropna()
    assert (values >= 0).all()
    assert (values <= 100).all()


def test_rsi_mean_reversion_produces_binary_signal(oscillating_prices):
    signal = rsi_mean_reversion_signals(oscillating_prices, period=14, buy_below=40, sell_above=60)
    assert set(signal.unique()).issubset({0, 1})
    # a wide oscillation should trigger at least one buy
    assert signal.sum() > 0
