"""Test the dispersion-rotation strategy against real market data.

Run this on a machine with internet access:

    pip install -e ".[live]"
    python scripts/real_data_test.py

It downloads ~25 years of daily prices for the nine SPDR sector ETFs,
runs the strategy, and prints it side by side with two benchmarks: an
equal-weight buy-and-hold of the same nine sectors, and SPY on its own.

The universe is deliberately sector ETFs rather than individual stocks.
Picking today's famous winners (NVDA, AAPL) would rig the result, because
the choice itself uses knowledge of how they turned out -- a bias that
makes almost any strategy look brilliant in hindsight. These nine sectors
have all existed since 1998 and were not chosen for their returns.

The strategy is also run twice, with and without the one-bar signal lag,
to show how much of any edge comes from the look-ahead the lag removes.
"""

from __future__ import annotations

import sys

import pandas as pd

from backtester.metrics import compute_metrics
from backtester.portfolio import (
    buy_and_hold_weights,
    dispersion_rotation_weights,
    run_portfolio_backtest,
)

SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
BENCHMARK = "SPY"
START = "1999-01-01"
INITIAL_CASH = 10_000.0
# A round-trip cost estimate per position changed, in cash units. Real
# rebalancing is not free, and a strategy that trades monthly needs to
# clear this bar to be worth preferring over doing nothing.
COMMISSION = 1.0


def download(tickers: list[str], start: str) -> pd.DataFrame:
    try:
        import yfinance as yf
    except ImportError:
        sys.exit('yfinance is not installed; run: pip install -e ".[live]"')

    data = yf.download(tickers, start=start, progress=False, auto_adjust=True)
    closes = data["Close"].dropna(how="any") if not data.empty else pd.DataFrame()
    if closes.empty:
        sys.exit(
            "No price data came back. yfinance prints its own errors above; the\n"
            "usual causes are no internet access or a network that blocks Yahoo\n"
            "Finance. This script needs to reach finance.yahoo.com to run."
        )
    return closes


def report(label: str, result, initial_cash: float) -> dict:
    metrics = compute_metrics(result, initial_cash=initial_cash)
    print(
        f"{label:<34}"
        f"{metrics['total_return']:>12.1%}"
        f"{metrics['cagr']:>10.2%}"
        f"{metrics['sharpe_ratio']:>10.2f}"
        f"{metrics['max_drawdown']:>12.1%}"
    )
    return metrics


def main() -> int:
    print(f"Downloading {len(SECTORS)} sector ETFs + {BENCHMARK} since {START}...")
    closes = download(SECTORS + [BENCHMARK], START)
    sectors = closes[SECTORS]
    spy = closes[[BENCHMARK]]
    print(f"{len(closes)} trading days, {closes.index[0].date()} to {closes.index[-1].date()}\n")

    header = f"{'':<34}{'Total':>12}{'CAGR':>10}{'Sharpe':>10}{'Max DD':>12}"
    print(header)
    print("-" * len(header))

    for lag, label in ((1, "Strategy (realistic, 1-bar lag)"), (0, "Strategy (with look-ahead)")):
        weights = dispersion_rotation_weights(sectors, top_k=3, rebalance="ME", lag=lag)
        result = run_portfolio_backtest(
            sectors, weights, initial_cash=INITIAL_CASH, commission=COMMISSION
        )
        report(label, result, INITIAL_CASH)

    report(
        "Buy & hold (9 sectors, equal wt)",
        run_portfolio_backtest(sectors, buy_and_hold_weights(sectors), initial_cash=INITIAL_CASH),
        INITIAL_CASH,
    )
    report(
        f"Buy & hold ({BENCHMARK})",
        run_portfolio_backtest(spy, buy_and_hold_weights(spy), initial_cash=INITIAL_CASH),
        INITIAL_CASH,
    )

    print(
        "\nThe row that matters is the realistic one. If it does not beat both\n"
        "buy & hold rows on return AND drawdown, the strategy is not worth\n"
        "trading -- an index fund does the same job with less effort and risk."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
