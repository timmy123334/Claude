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
from pathlib import Path

from .data import fetch_yfinance, load_csv
from .engine import run_backtest
from .metrics import compute_metrics
from .portfolio import combine_closes, dispersion_rotation_weights, run_portfolio_backtest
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


def _cmd_portfolio(args: argparse.Namespace) -> int:
    if bool(args.symbols) == bool(args.files):
        raise ValueError("pass either CSV file paths or --symbols, not both")

    price_frames: dict[str, object] = {}
    if args.symbols:
        for symbol in args.symbols:
            price_frames[symbol.upper()] = fetch_yfinance(symbol, start=args.start, end=args.end)
    else:
        for path in args.files:
            price_frames[Path(path).stem.upper()] = load_csv(path)

    if len(price_frames) < 2:
        raise ValueError("portfolio strategy needs at least 2 symbols")
    if args.top_k > len(price_frames):
        raise ValueError(f"--top-k ({args.top_k}) cannot exceed the number of symbols ({len(price_frames)})")

    closes = combine_closes(price_frames)
    weights = dispersion_rotation_weights(
        closes,
        momentum_lookback=args.momentum_lookback,
        vol_lookback=args.vol_lookback,
        regime_window=args.regime_window,
        top_k=args.top_k,
        rebalance=args.rebalance,
    )
    result = run_portfolio_backtest(closes, weights, initial_cash=args.cash, commission=args.commission)
    metrics = compute_metrics(result, initial_cash=args.cash)

    print(f"Strategy: dispersion-rotation ({', '.join(sorted(price_frames))})")
    print(f"Bars: {len(closes)}   Rebalances: {len(weights)}")
    for key, value in metrics.items():
        if isinstance(value, float):
            print(f"  {key}: {value:.4f}")
        else:
            print(f"  {key}: {value}")

    if len(weights):
        last_weights = weights.iloc[-1]
        held = last_weights[last_weights > 1e-9].sort_values(ascending=False)
        print("Final target weights:")
        for symbol, w in held.items():
            print(f"  {symbol}: {w:.2%}")
        cash_weight = 1 - held.sum()
        if cash_weight > 1e-6:
            print(f"  CASH: {cash_weight:.2%}")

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

    portfolio_parser = subparsers.add_parser(
        "portfolio", help="Run the dispersion-rotation portfolio strategy across multiple symbols"
    )
    portfolio_parser.add_argument(
        "files", nargs="*", help="CSV file paths, one per symbol (symbol name taken from the filename)"
    )
    portfolio_parser.add_argument("--symbols", nargs="+", help="Fetch data for these tickers via yfinance")
    portfolio_parser.add_argument("--start", help="[--symbols] start date, e.g. 2020-01-01")
    portfolio_parser.add_argument("--end", help="[--symbols] end date, e.g. 2024-01-01")
    portfolio_parser.add_argument("--cash", type=float, default=10_000.0, help="Starting cash")
    portfolio_parser.add_argument(
        "--commission", type=float, default=0.0, help="Flat fee per symbol traded at each rebalance"
    )
    portfolio_parser.add_argument(
        "--momentum-lookback", type=int, default=126, help="Trailing bars for momentum ranking"
    )
    portfolio_parser.add_argument(
        "--vol-lookback", type=int, default=63, help="Trailing bars for inverse-volatility weighting"
    )
    portfolio_parser.add_argument(
        "--regime-window",
        type=int,
        default=126,
        help="Trailing bars used to rescale dispersion into a 0-1 concentration factor",
    )
    portfolio_parser.add_argument("--top-k", type=int, default=3, help="Number of top-momentum names to concentrate into")
    portfolio_parser.add_argument(
        "--rebalance", default="ME", help="Pandas offset alias for the rebalance calendar, e.g. ME, W"
    )
    portfolio_parser.set_defaults(func=_cmd_portfolio)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
