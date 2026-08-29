"""Trading strategies that turn a price DataFrame into a position signal.

A signal is a pandas Series aligned to the price index, valued 1 while the
strategy wants to be fully invested (long) and 0 while flat. The backtest
engine acts on transitions between these values.
"""

from __future__ import annotations

import pandas as pd


def sma_crossover_signals(prices: pd.DataFrame, fast: int, slow: int) -> pd.Series:
    """Go long while the fast moving average is above the slow one."""
    if fast >= slow:
        raise ValueError("fast window must be smaller than slow window")
    fast_ma = prices["close"].rolling(fast).mean()
    slow_ma = prices["close"].rolling(slow).mean()
    signal = (fast_ma > slow_ma).astype(int)
    signal[fast_ma.isna() | slow_ma.isna()] = 0
    return signal


def rsi(closes: pd.Series, period: int = 14) -> pd.Series:
    """Relative Strength Index, 0-100."""
    delta = closes.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(period).mean()
    avg_loss = loss.rolling(period).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def rsi_mean_reversion_signals(
    prices: pd.DataFrame,
    period: int = 14,
    buy_below: float = 30,
    sell_above: float = 70,
) -> pd.Series:
    """Buy when RSI drops below `buy_below`, sell when it rises above `sell_above`."""
    r = rsi(prices["close"], period)
    signal = pd.Series(0, index=prices.index)
    position = 0
    for date, value in r.items():
        if pd.notna(value):
            if position == 0 and value < buy_below:
                position = 1
            elif position == 1 and value > sell_above:
                position = 0
        signal[date] = position
    return signal
