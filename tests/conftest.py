import math

import pandas as pd
import pytest


@pytest.fixture
def trending_prices() -> pd.DataFrame:
    """100 bars that fall for 40 days then rise for 60 — good for testing
    that an SMA crossover actually catches the uptrend.
    """
    dates = pd.date_range("2020-01-01", periods=100, freq="D")
    closes = []
    price = 100.0
    for i in range(100):
        price += -0.5 if i < 40 else 1.0
        closes.append(price)
    df = pd.DataFrame(
        {
            "open": closes,
            "high": [c + 1 for c in closes],
            "low": [c - 1 for c in closes],
            "close": closes,
            "volume": [1_000] * 100,
        },
        index=dates,
    )
    df.index.name = "date"
    return df


@pytest.fixture
def oscillating_prices() -> pd.DataFrame:
    """100 bars oscillating in a sine wave around 100 — good for testing
    RSI mean reversion (buys dips, sells rallies).
    """
    dates = pd.date_range("2020-01-01", periods=100, freq="D")
    closes = [100 + 15 * math.sin(i / 5) for i in range(100)]
    df = pd.DataFrame(
        {
            "open": closes,
            "high": [c + 1 for c in closes],
            "low": [c - 1 for c in closes],
            "close": closes,
            "volume": [1_000] * 100,
        },
        index=dates,
    )
    df.index.name = "date"
    return df
