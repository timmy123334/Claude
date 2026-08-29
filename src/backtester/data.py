"""Load historical price data for backtesting.

`load_csv` reads a local CSV file (the common case; export one from your
broker or download one from any market-data site). `fetch_yfinance` is an
optional convenience for pulling live data when you have internet access
and the `yfinance` package installed (`pip install "datatidy[live]"`) —
it is not exercised by the test suite since it requires network access.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = {"open", "high", "low", "close"}


def load_csv(path: str | Path, date_column: str = "Date") -> pd.DataFrame:
    """Load a CSV of OHLC(V) bars into a DataFrame indexed by date.

    Column names are matched case-insensitively; the result always has
    lowercase columns: open, high, low, close, and volume if present.
    """
    df = pd.read_csv(path)
    df.columns = [str(c).strip().lower() for c in df.columns]
    date_col = date_column.lower()
    if date_col not in df.columns:
        raise ValueError(f"date column {date_column!r} not found; got columns {list(df.columns)}")

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"missing required columns: {sorted(missing)}")

    df[date_col] = pd.to_datetime(df[date_col])
    df = df.set_index(date_col).sort_index()
    df.index.name = "date"
    return df


def fetch_yfinance(symbol: str, start: str | None = None, end: str | None = None) -> pd.DataFrame:
    """Download OHLCV data for `symbol` via yfinance. Requires internet access."""
    try:
        import yfinance as yf
    except ImportError as exc:
        raise ImportError(
            "yfinance is not installed; run: pip install \"datatidy[live]\""
        ) from exc

    df = yf.download(symbol, start=start, end=end, progress=False)
    if df.empty:
        raise ValueError(f"no data returned for symbol {symbol!r}")
    df.columns = [str(c).lower() for c in df.columns]
    df.index.name = "date"
    return df
