"""Simulate a long/flat single-asset trading strategy over historical bars."""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd


@dataclass
class Trade:
    entry_date: object
    exit_date: object
    entry_price: float
    exit_price: float
    shares: float
    pnl: float
    return_pct: float


@dataclass
class BacktestResult:
    equity_curve: pd.Series
    trades: list[Trade] = field(default_factory=list)

    @property
    def final_value(self) -> float:
        return float(self.equity_curve.iloc[-1])


def run_backtest(
    prices: pd.DataFrame,
    signal: pd.Series,
    initial_cash: float = 10_000.0,
    commission: float = 0.0,
) -> BacktestResult:
    """Simulate going all-in when `signal` turns 1 and fully exiting when it
    turns back to 0, buying/selling at each bar's close price.

    `commission` is a flat fee (in cash units) charged on each entry and exit.
    """
    if not prices.index.equals(signal.index):
        raise ValueError("signal must be aligned to the same index as prices")

    cash = initial_cash
    shares = 0.0
    entry_price: float | None = None
    entry_date = None
    prev_signal = 0
    equity_values = []
    trades: list[Trade] = []

    for date, row in prices.iterrows():
        price = float(row["close"])
        sig = signal.loc[date]
        sig = 0 if pd.isna(sig) else int(sig)

        if sig == 1 and prev_signal == 0:
            shares = max(cash - commission, 0.0) / price
            cash = 0.0
            entry_price = price
            entry_date = date
        elif sig == 0 and prev_signal == 1:
            proceeds = shares * price - commission
            cost_basis = shares * entry_price
            pnl = proceeds - cost_basis
            trades.append(
                Trade(
                    entry_date=entry_date,
                    exit_date=date,
                    entry_price=entry_price,
                    exit_price=price,
                    shares=shares,
                    pnl=pnl,
                    return_pct=pnl / cost_basis if cost_basis else 0.0,
                )
            )
            cash = proceeds
            shares = 0.0
            entry_price = None
            entry_date = None

        equity_values.append(cash + shares * price)
        prev_signal = sig

    equity_curve = pd.Series(equity_values, index=prices.index, name="equity")
    return BacktestResult(equity_curve=equity_curve, trades=trades)
