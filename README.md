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
