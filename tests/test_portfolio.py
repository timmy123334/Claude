import pandas as pd
import pytest

from backtester.portfolio import (
    buy_and_hold_weights,
    combine_closes,
    concentrated_weights,
    dispersion_regime,
    dispersion_rotation_weights,
    inverse_vol_weights,
    momentum_scores,
    run_portfolio_backtest,
)


def _closes(columns: dict[str, list[float]]) -> pd.DataFrame:
    n = len(next(iter(columns.values())))
    dates = pd.date_range("2020-01-01", periods=n, freq="D")
    return pd.DataFrame(columns, index=dates)


def test_combine_closes_aligns_on_shared_dates():
    a = pd.DataFrame({"close": [1, 2, 3]}, index=pd.date_range("2020-01-01", periods=3, freq="D"))
    b = pd.DataFrame({"close": [10, 20, 30]}, index=pd.date_range("2020-01-02", periods=3, freq="D"))

    panel = combine_closes({"A": a, "B": b})

    assert list(panel.columns) == ["A", "B"]
    assert len(panel) == 2
    assert panel.loc["2020-01-02", "A"] == 2
    assert panel.loc["2020-01-02", "B"] == 10


def test_combine_closes_rejects_empty_input():
    with pytest.raises(ValueError):
        combine_closes({})


def test_combine_closes_rejects_no_overlap():
    a = pd.DataFrame({"close": [1, 2]}, index=pd.date_range("2020-01-01", periods=2, freq="D"))
    b = pd.DataFrame({"close": [1, 2]}, index=pd.date_range("2030-01-01", periods=2, freq="D"))
    with pytest.raises(ValueError):
        combine_closes({"A": a, "B": b})


def test_momentum_scores_matches_trailing_return():
    closes = _closes({"A": [100, 100, 100, 110, 121]})
    scores = momentum_scores(closes, lookback=2)

    assert scores["A"].iloc[2] == pytest.approx(0.0)
    assert scores["A"].iloc[4] == pytest.approx(0.21)


def test_momentum_scores_rejects_bad_lookback():
    with pytest.raises(ValueError):
        momentum_scores(_closes({"A": [1, 2, 3]}), lookback=0)


def test_inverse_vol_weights_favor_the_calmer_asset():
    steady = [100 + 0.1 * i for i in range(60)]
    jumpy = [100 + (5 if i % 2 == 0 else -5) for i in range(60)]
    closes = _closes({"CALM": steady, "WILD": jumpy})

    weights = inverse_vol_weights(closes, lookback=20)
    last = weights.iloc[-1]

    assert last["CALM"] > last["WILD"]
    assert last.sum() == pytest.approx(1.0)


def test_inverse_vol_weights_rejects_bad_lookback():
    with pytest.raises(ValueError):
        inverse_vol_weights(_closes({"A": [1, 2, 3]}), lookback=1)


def test_dispersion_regime_bounded_between_0_and_1():
    momentum = _closes(
        {
            "A": [0.1 * (i % 7) for i in range(80)],
            "B": [-0.05 * (i % 5) for i in range(80)],
            "C": [0.02 * (i % 3) for i in range(80)],
        }
    )
    factor = dispersion_regime(momentum, window=20).dropna()

    assert (factor >= 0.0).all()
    assert (factor <= 1.0).all()


def test_dispersion_regime_rejects_bad_window():
    with pytest.raises(ValueError):
        dispersion_regime(_closes({"A": [0.1, 0.2]}), window=1)


def test_concentrated_weights_picks_top_k_positive_momentum():
    momentum = _closes({"A": [0.10], "B": [0.05], "C": [-0.02], "D": [0.20]})

    weights = concentrated_weights(momentum, top_k=2)
    row = weights.iloc[0]

    assert set(row[row > 0].index) == {"A", "D"}
    assert row["A"] == pytest.approx(0.5)
    assert row["D"] == pytest.approx(0.5)
    assert row.sum() == pytest.approx(1.0)


def test_concentrated_weights_leaves_cash_when_too_few_qualify():
    momentum = _closes({"A": [0.10], "B": [-0.05]})

    weights = concentrated_weights(momentum, top_k=2)

    assert weights.iloc[0].sum() == pytest.approx(0.5)


def test_concentrated_weights_rejects_bad_top_k():
    with pytest.raises(ValueError):
        concentrated_weights(_closes({"A": [0.1]}), top_k=0)


def test_dispersion_rotation_weights_rows_sum_to_at_most_one():
    n = 260
    closes = _closes(
        {
            "WINNER": [100 * (1.01**i) for i in range(n)],
            "LOSER": [100 * (0.995**i) for i in range(n)],
            "FLAT": [100.0 for _ in range(n)],
        }
    )

    weights = dispersion_rotation_weights(
        closes, momentum_lookback=20, vol_lookback=20, regime_window=30, top_k=2, rebalance="ME"
    )

    assert len(weights) > 0
    assert (weights >= 0).all().all()
    assert (weights.sum(axis=1) <= 1.0 + 1e-9).all()
    # the rebalance calendar should only select dates that exist in closes
    assert weights.index.isin(closes.index).all()


def test_dispersion_rotation_weights_lag_shifts_the_signal():
    n = 260
    closes = _closes(
        {
            "WINNER": [100 * (1.01**i) for i in range(n)],
            "LOSER": [100 * (0.995**i) for i in range(n)],
            "FLAT": [100.0 for _ in range(n)],
        }
    )
    kwargs = dict(momentum_lookback=20, vol_lookback=20, regime_window=30, top_k=2, rebalance="ME")

    lagged = dispersion_rotation_weights(closes, lag=1, **kwargs)
    unlagged = dispersion_rotation_weights(closes, lag=0, **kwargs)

    # same rebalance calendar, but the traded weights are not the same numbers
    assert list(lagged.index) == list(unlagged.index)
    assert not lagged.equals(unlagged)


def test_dispersion_rotation_weights_rejects_negative_lag():
    closes = _closes({"A": [100, 101], "B": [50, 51]})
    with pytest.raises(ValueError):
        dispersion_rotation_weights(closes, top_k=1, lag=-1)


def test_buy_and_hold_weights_split_evenly_and_trade_once():
    closes = _closes({"A": [100, 110, 120], "B": [50, 55, 60], "C": [10, 11, 12]})

    weights = buy_and_hold_weights(closes)

    assert len(weights) == 1
    assert weights.index[0] == closes.index[0]
    assert weights.iloc[0].sum() == pytest.approx(1.0)
    assert weights.iloc[0].tolist() == pytest.approx([1 / 3] * 3)


def test_buy_and_hold_doubles_when_the_market_doubles():
    closes = _closes({"A": [100, 200], "B": [50, 100]})

    result = run_portfolio_backtest(closes, buy_and_hold_weights(closes), initial_cash=1000.0)

    assert result.equity_curve.iloc[-1] == pytest.approx(2000.0)


def test_dispersion_rotation_weights_rejects_top_k_too_large():
    closes = _closes({"A": [100, 101], "B": [50, 51]})
    with pytest.raises(ValueError):
        dispersion_rotation_weights(closes, top_k=5)


def test_run_portfolio_backtest_tracks_manual_rebalance():
    closes = _closes({"A": [100, 110, 121], "B": [50, 50, 50]})
    weights = pd.DataFrame({"A": [1.0], "B": [0.0]}, index=[closes.index[0]])

    result = run_portfolio_backtest(closes, weights, initial_cash=1000.0)

    assert result.equity_curve.iloc[0] == pytest.approx(1000.0)
    assert result.equity_curve.iloc[-1] == pytest.approx(1210.0)


def test_run_portfolio_backtest_splits_cash_by_weight():
    closes = _closes({"A": [100, 200], "B": [100, 50]})
    weights = pd.DataFrame({"A": [0.5], "B": [0.5]}, index=[closes.index[0]])

    result = run_portfolio_backtest(closes, weights, initial_cash=1000.0)

    # 5 shares of A (500 -> 1000) + 5 shares of B (500 -> 250) = 1250
    assert result.equity_curve.iloc[-1] == pytest.approx(1250.0)


def test_run_portfolio_backtest_commission_reduces_final_value():
    closes = _closes({"A": [100, 110], "B": [50, 55]})
    weights = pd.DataFrame({"A": [0.5], "B": [0.5]}, index=[closes.index[0]])

    plain = run_portfolio_backtest(closes, weights, initial_cash=1000.0)
    with_fee = run_portfolio_backtest(closes, weights, initial_cash=1000.0, commission=5.0)

    assert with_fee.equity_curve.iloc[-1] < plain.equity_curve.iloc[-1]


def test_run_portfolio_backtest_rejects_rebalance_dates_outside_closes():
    closes = _closes({"A": [100, 101], "B": [50, 51]})
    bad_date = pd.Timestamp("2019-01-01")
    weights = pd.DataFrame({"A": [1.0], "B": [0.0]}, index=[bad_date])

    with pytest.raises(ValueError):
        run_portfolio_backtest(closes, weights, initial_cash=1000.0)
