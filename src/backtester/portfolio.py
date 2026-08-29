"""Dispersion-adaptive momentum rotation: a multi-asset portfolio strategy.

How much a portfolio should concentrate into its strongest trending names,
versus spread evenly across the universe for safety, is not a static
choice -- it should depend on the market regime. When performance across
the universe is highly *dispersed* (some names trending hard while others
lag or fall), picking winners is rewarded, so the portfolio concentrates
into top-momentum names. When dispersion is low (the whole universe moves
together, an index-driven regime), individual stock-picking adds little,
so the portfolio spreads risk broadly instead, weighted inversely to each
asset's volatility. A rolling percentile rank of cross-sectional dispersion
sets the blend between these two postures continuously, rather than
switching on a hard threshold. A trend filter also lets the concentrated
side of the portfolio sit in cash when too few names have positive
momentum, instead of forcing capital into laggards.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd


def combine_closes(price_frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Build a date x symbol close-price panel from per-symbol OHLC frames,
    aligned on the dates they all share.
    """
    if not price_frames:
        raise ValueError("price_frames must not be empty")

    panel = pd.DataFrame({symbol: df["close"] for symbol, df in price_frames.items()})
    panel = panel.dropna(how="any")
    if panel.empty:
        raise ValueError("no overlapping dates across price_frames")
    return panel


def momentum_scores(closes: pd.DataFrame, lookback: int) -> pd.DataFrame:
    """Trailing total return over `lookback` bars, per asset."""
    if lookback < 1:
        raise ValueError("lookback must be >= 1")
    return closes / closes.shift(lookback) - 1


def realized_vol(closes: pd.DataFrame, lookback: int) -> pd.DataFrame:
    """Trailing standard deviation of daily returns, per asset."""
    if lookback < 2:
        raise ValueError("lookback must be >= 2")
    return closes.pct_change().rolling(lookback).std()


def inverse_vol_weights(closes: pd.DataFrame, lookback: int) -> pd.DataFrame:
    """Diversified base weights: each asset weighted inversely to its
    trailing volatility, normalized to sum to 1 across the universe.
    """
    vol = realized_vol(closes, lookback)
    inverse = (1.0 / vol).mask(lambda x: ~np.isfinite(x))
    total = inverse.sum(axis=1, min_count=1)
    weights = inverse.div(total, axis=0)
    return weights.fillna(0.0)


def dispersion_regime(momentum: pd.DataFrame, window: int = 126) -> pd.Series:
    """Rescale cross-sectional dispersion of momentum scores into a 0-1
    'concentration factor' using its own trailing history: 1 means today's
    dispersion is the highest seen in the trailing `window`, so the
    strategy should concentrate; 0 means the lowest, so it should
    diversify. Falls back to a neutral 0.5 while there isn't yet enough
    history to tell high from low.
    """
    if window < 2:
        raise ValueError("window must be >= 2")

    cross_sectional_std = momentum.std(axis=1, skipna=True)
    rolling_min = cross_sectional_std.rolling(window).min()
    rolling_max = cross_sectional_std.rolling(window).max()
    span = rolling_max - rolling_min

    factor = (cross_sectional_std - rolling_min) / span
    factor = factor.where(span > 0, 0.5)
    return factor.clip(0.0, 1.0)


def concentrated_weights(momentum: pd.DataFrame, top_k: int) -> pd.DataFrame:
    """Equal-weight the top `top_k` assets with positive momentum on each
    date. When fewer than `top_k` assets qualify, the unfilled slots are
    left as cash rather than forced into a laggard.
    """
    if top_k < 1:
        raise ValueError("top_k must be >= 1")

    weights = pd.DataFrame(0.0, index=momentum.index, columns=momentum.columns)
    for date, row in momentum.iterrows():
        eligible = row[row > 0].dropna()
        if eligible.empty:
            continue
        chosen = eligible.sort_values(ascending=False).head(top_k)
        weights.loc[date, chosen.index] = 1.0 / top_k
    return weights


def dispersion_rotation_weights(
    closes: pd.DataFrame,
    momentum_lookback: int = 126,
    vol_lookback: int = 63,
    regime_window: int = 126,
    top_k: int = 3,
    rebalance: str = "ME",
    lag: int = 1,
) -> pd.DataFrame:
    """The full strategy: blend concentrated top-momentum picks with a
    diversified inverse-vol basket, weighted by the dispersion regime,
    sampled onto a rebalance calendar (a pandas offset alias, e.g. `"ME"`
    for month-end or `"W"` for weekly).

    `lag` is how many bars old the signal must be at the moment it is
    traded on, and it exists to keep the backtest honest. The engine
    rebalances at a bar's close, so a lag of 0 would decide what to buy
    using the very closing prices it then trades at -- information a real
    trader does not have until the moment has passed. The default of 1
    bar means every decision is made from data that was already public,
    which is the realistic case; set it to 0 only to measure how much that
    look-ahead was worth.

    Returns a weight matrix indexed by rebalance date; each row sums to at
    most 1, with any shortfall held as cash.
    """
    if top_k > closes.shape[1]:
        raise ValueError("top_k cannot exceed the number of assets")
    if lag < 0:
        raise ValueError("lag must be >= 0")

    momentum = momentum_scores(closes, momentum_lookback)
    diversified = inverse_vol_weights(closes, vol_lookback)
    concentrated = concentrated_weights(momentum, top_k)
    concentration_factor = dispersion_regime(momentum, regime_window)

    blended = concentrated.mul(concentration_factor, axis=0) + diversified.mul(
        1 - concentration_factor, axis=0
    )
    blended = blended.shift(lag)

    rebalance_dates = closes.index.to_series().resample(rebalance).last().dropna()
    weights = blended.reindex(pd.DatetimeIndex(rebalance_dates.to_numpy()))
    weights = weights.dropna(how="all").fillna(0.0)
    return weights


def buy_and_hold_weights(closes: pd.DataFrame) -> pd.DataFrame:
    """The benchmark to beat: put everything in on day one, split evenly
    across the universe, and never trade again.
    """
    n = closes.shape[1]
    return pd.DataFrame(1.0 / n, index=closes.index[:1], columns=closes.columns)


@dataclass
class PortfolioResult:
    equity_curve: pd.Series
    trades: list = field(default_factory=list)

    @property
    def final_value(self) -> float:
        return float(self.equity_curve.iloc[-1])


def run_portfolio_backtest(
    closes: pd.DataFrame,
    weights: pd.DataFrame,
    initial_cash: float = 10_000.0,
    commission: float = 0.0,
) -> PortfolioResult:
    """Rebalance a multi-asset portfolio to `weights` on each of its
    rebalance dates, holding fixed share counts in between and marking to
    market off `closes` every day. `commission` is a flat fee charged per
    symbol whose position changes at a rebalance.
    """
    if not weights.index.isin(closes.index).all():
        raise ValueError("every rebalance date in weights must appear in closes.index")

    shares = pd.Series(0.0, index=closes.columns)
    cash = initial_cash
    equity_values = []
    rebalance_dates = set(weights.index)

    for date, price_row in closes.iterrows():
        if date in rebalance_dates:
            portfolio_value = cash + float((shares * price_row).sum())
            target_dollars = weights.loc[date] * portfolio_value
            target_shares = target_dollars / price_row

            traded = (target_shares - shares).abs() * price_row > 1e-8
            cash = portfolio_value - float(target_dollars.sum()) - commission * int(traded.sum())
            shares = target_shares

        equity_values.append(cash + float((shares * price_row).sum()))

    equity_curve = pd.Series(equity_values, index=closes.index, name="equity")
    return PortfolioResult(equity_curve=equity_curve)
