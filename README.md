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
