# datatidy

Small, dependency-free utilities for cleaning, validating, and summarizing
tabular data represented as `list[dict]` records — the kind of thing you get
back from `csv.DictReader` or a JSON array of objects.

## Install (editable, for development)

```bash
pip install -e ".[dev]"
```

## Usage

```python
from datatidy import read_csv, drop_missing, coerce_types, summarize

records = read_csv("people.csv")
records = drop_missing(records, columns=["email"])
records = coerce_types(records, {"age": int})
print(summarize(records))
```

## Command-line interface

```bash
datatidy summarize people.csv
datatidy clean people.csv --dedupe --dedupe-keys email --output cleaned.csv
datatidy clean people.csv --drop-missing --drop-missing-columns email
```

Supports both `.csv` and `.json` (a JSON array of objects) files, chosen by
file extension.

## Modules

- `datatidy.io` — `read_csv`, `write_csv`, `read_json`, `write_json`
- `datatidy.clean` — `drop_missing`, `fill_missing`, `dedupe`
- `datatidy.validate` — `validate_schema`, `coerce_types`
- `datatidy.summary` — `summarize`
- `datatidy.cli` — the `datatidy` command-line entrypoint

## Tests

```bash
pytest
```

---

# backtester

A simple long/flat backtesting engine for stock trading strategies: give it
historical price data and a strategy, and it simulates buying/selling over
time and reports performance (total return, CAGR, Sharpe ratio, max
drawdown, win rate).

## Data

Either point it at a local CSV with `Date, Open, High, Low, Close` columns,
or fetch data automatically by ticker symbol via
[yfinance](https://pypi.org/project/yfinance/) (requires internet access
and `pip install -e ".[live]"`):

```bash
backtester run --symbol AAPL --start 2020-01-01 --strategy sma --fast 20 --slow 50
backtester run my_prices.csv --strategy rsi --period 14 --buy-below 30 --sell-above 70
```

## Built-in strategies

- `sma` — SMA crossover: long while the fast moving average is above the slow one.
- `rsi` — RSI mean reversion: buy when RSI drops below a threshold, sell when it rises above another.

## Library usage

```python
from backtester import load_csv, sma_crossover_signals, run_backtest, compute_metrics

prices = load_csv("my_prices.csv")
signal = sma_crossover_signals(prices, fast=20, slow=50)
result = run_backtest(prices, signal, initial_cash=10_000)
print(compute_metrics(result, initial_cash=10_000))
```

## Portfolio strategy: dispersion-adaptive momentum rotation

How much a portfolio should concentrate into its strongest trending names,
versus spread evenly across the universe for safety, is not a static
choice — it depends on the market regime. This strategy sets that blend
continuously:

- **High cross-sectional dispersion** (some names trending hard, others
  lagging or falling) → picking winners is rewarded, so the portfolio
  concentrates into the top-`k` names by trailing momentum.
- **Low dispersion** (the whole universe moves together) → stock-picking
  adds little, so the portfolio spreads risk broadly instead, weighted
  inversely to each asset's volatility.
- The blend is set by a rolling percentile rank of today's dispersion
  against its own trailing history, not a hard on/off switch. A trend
  filter also lets the concentrated side sit in cash when fewer than `k`
  names have positive momentum, instead of forcing capital into laggards.

```bash
backtester portfolio AAPL.csv MSFT.csv GOOG.csv AMZN.csv NVDA.csv --top-k 2
backtester portfolio --symbols AAPL MSFT GOOG AMZN NVDA --start 2018-01-01 --top-k 2
```

### Does it actually work?

Unknown. The test suite proves the code does what it claims; it says
nothing about whether the strategy makes money. To find out, run it
against real market data on a machine with internet access:

```bash
pip install -e ".[live]"
python scripts/real_data_test.py
```

That downloads ~25 years of daily prices for the nine SPDR sector ETFs and
prints the strategy beside two benchmarks — equal-weight buy-and-hold of
the same sectors, and SPY alone. If the strategy doesn't beat both on
return *and* drawdown, it isn't worth trading.

Two things that test does deliberately, because they are the usual ways a
backtest flatters itself:

- **A fixed universe.** Sector ETFs, not individual stocks. Picking
  today's famous winners would use knowledge of how they turned out and
  make almost any strategy look brilliant.
- **A signal lag.** `dispersion_rotation_weights(..., lag=1)` — the
  default — makes each decision from data that was already public when
  the trade happens. `lag=0` decides using the same closing prices it
  then trades at, which no real trader can do; the script reports both so
  you can see how much of any edge is that illusion.

```python
from backtester import combine_closes, dispersion_rotation_weights, run_portfolio_backtest, compute_metrics, load_csv

closes = combine_closes({
    "AAPL": load_csv("AAPL.csv"),
    "MSFT": load_csv("MSFT.csv"),
    "GOOG": load_csv("GOOG.csv"),
})
weights = dispersion_rotation_weights(closes, top_k=2)
result = run_portfolio_backtest(closes, weights, initial_cash=10_000)
print(compute_metrics(result, initial_cash=10_000))
```
