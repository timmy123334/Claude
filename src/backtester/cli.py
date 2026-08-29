"""Command-line interface for backtester.

Usage:
    backtester run --symbol AAPL --start 2020-01-01 --strategy sma --fast 10 --slow 50
    backtester run PRICES.csv --strategy rsi --period 14 --buy-below 30 --sell-above 70

Fetching by --symbol requires internet access and the optional yfinance
dependency (pip install "datatidy[live]"). A local CSV works everywhere.
"""

from __future__ import annotations

import argparse
import sys

from .data import fetch_yfinance, load_csv
from .engine import run_backtest
from .metrics import compute_metrics
from .strategy import rsi_mean_reversion_signals, sma_crossover_signals


def _cmd_run(args: argparse.Namespace) -> int:
    if bool(args.symbol) == bool(args.file):
        raise ValueError("pass exactly one of a CSV file path or --symbol")

    if args.symbol:
        prices = fetch_yfinance(args.symbol, start=args.start, end=args.end)
    else:
        prices = load_csv(args.file)

    if args.strategy == "sma":
        signal = sma_crossover_signals(prices, fast=args.fast, slow=args.slow)
    elif args.strategy == "rsi":
        signal = rsi_mean_reversion_signals(
            prices, period=args.period, buy_below=args.buy_below, sell_above=args.sell_above
        )
    else:
        raise ValueError(f"unknown strategy {args.strategy!r}")

    result = run_backtest(prices, signal, initial_cash=args.cash, commission=args.commission)
    metrics = compute_metrics(result, initial_cash=args.cash)

    print(f"Strategy: {args.strategy}")
    print(f"Bars: {len(prices)}")
    for key, value in metrics.items():
        if isinstance(value, float):
            print(f"  {key}: {value:.4f}")
        else:
            print(f"  {key}: {value}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="backtester")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Run a backtest against price data")
    run_parser.add_argument(
        "file",
        nargs="?",
        help="Path to a CSV file with Date, Open, High, Low, Close columns (omit if using --symbol)",
    )
    run_parser.add_argument("--symbol", help="Fetch data for this ticker via yfinance instead of a CSV file")
    run_parser.add_argument("--start", help="[--symbol] start date, e.g. 2020-01-01")
    run_parser.add_argument("--end", help="[--symbol] end date, e.g. 2024-01-01")
    run_parser.add_argument("--strategy", choices=["sma", "rsi"], required=True)
    run_parser.add_argument("--cash", type=float, default=10_000.0, help="Starting cash")
    run_parser.add_argument("--commission", type=float, default=0.0, help="Flat fee per trade")

    run_parser.add_argument("--fast", type=int, default=10, help="[sma] fast moving-average window")
    run_parser.add_argument("--slow", type=int, default=50, help="[sma] slow moving-average window")

    run_parser.add_argument("--period", type=int, default=14, help="[rsi] lookback period")
    run_parser.add_argument("--buy-below", type=float, default=30, help="[rsi] buy when RSI drops below this")
    run_parser.add_argument("--sell-above", type=float, default=70, help="[rsi] sell when RSI rises above this")

    run_parser.set_defaults(func=_cmd_run)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
