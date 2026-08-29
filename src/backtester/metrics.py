"""Performance metrics computed from a BacktestResult."""

from __future__ import annotations

from .engine import BacktestResult

TRADING_DAYS_PER_YEAR = 252


def compute_metrics(
    result: BacktestResult,
    initial_cash: float,
    periods_per_year: int = TRADING_DAYS_PER_YEAR,
) -> dict[str, float]:
    equity = result.equity_curve
    final_value = result.final_value

    total_return = final_value / initial_cash - 1

    n_periods = len(equity)
    years = n_periods / periods_per_year
    cagr = (final_value / initial_cash) ** (1 / years) - 1 if years > 0 and final_value > 0 else float("nan")

    daily_returns = equity.pct_change().dropna()
    std = daily_returns.std()
    sharpe_ratio = (daily_returns.mean() / std) * (periods_per_year**0.5) if std else float("nan")

    running_max = equity.cummax()
    drawdown = equity / running_max - 1
    max_drawdown = float(drawdown.min())

    wins = [t for t in result.trades if t.pnl > 0]
    win_rate = len(wins) / len(result.trades) if result.trades else float("nan")

    return {
        "final_value": final_value,
        "total_return": total_return,
        "cagr": cagr,
        "sharpe_ratio": float(sharpe_ratio) if sharpe_ratio == sharpe_ratio else float("nan"),
        "max_drawdown": max_drawdown,
        "num_trades": len(result.trades),
        "win_rate": win_rate,
    }
