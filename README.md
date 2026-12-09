# DataWeave

**Clean, validate and profile tabular data from the command line — with zero dependencies.**

DataWeave is a small ETL-style toolkit for the messy files every team actually
receives: CSV exports with padded names, duplicated rows, missing values and
columns that were supposed to be numbers. You describe the cleanup as a
**JSON pipeline**, the expected shape as a **JSON schema**, and DataWeave does
the rest — then proves the result is clean before you ship it anywhere.

```
CSV / JSON / JSONL ──► pipeline (JSON) ──► schema validation ──► CSV / JSON / JSONL / SQLite
```

![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![License](https://img.shields.io/badge/license-MIT-green) ![Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)

## Why it exists

- Spreadsheets and hand-rolled scripts hide data rules in code nobody can review.
- DataWeave makes the rules **data**: pipelines and schemas are JSON files you
  can diff, version and reuse across jobs.
- Validation reports **every** problem (row, column, rule) instead of crashing
  on the first bad cell — and casting never raises, so one dirty row doesn't
  kill a long job.

## Install

```bash
pip install .          # provides the `dataweave` command
# or just run it in place:
python -m dataweave --help
```

Requires Python 3.10+. No third-party packages.

## Quick start

```bash
# 1. Profile a dataset (add --html report.html for a visual report)
python -m dataweave profile examples/customers_raw.csv

# 2. Clean it with a pipeline and validate the result against a schema
python -m dataweave run examples/customers_raw.csv \
  --pipeline examples/pipeline.json \
  --schema examples/schema.json \
  --out customers_clean.csv --report validation.json

# 3. Validate the raw file on its own — every problem is listed
#    (exit code 1; note CSV values arrive as strings until a pipeline casts them)
python -m dataweave validate examples/customers_raw.csv --schema examples/schema.json
```

Pipeline run log:

```
[0] trim: 9 -> 9 rows cells_trimmed=2
[1] cast: 9 -> 9 rows cells_failed_to_cast=0
[2] dedupe: 9 -> 8 rows rows_removed=1
[3] filter: 8 -> 7 rows rows_removed=1
[4] fill_missing: 7 -> 7 rows cells_filled=2
[5] sort: 7 -> 7 rows
wrote 7 rows x 7 columns to customers_clean.csv
validation: OK (0 issue(s) in 7 rows)
```

## Pipelines

A pipeline is a JSON list of steps. Available operations:

| Op                | What it does                                                        |
|-------------------|---------------------------------------------------------------------|
| `trim`            | Strip/collapse whitespace in string cells (empty → missing).        |
| `cast`            | Convert columns to `int` / `float` / `bool` / `date` / `string`.    |
| `dedupe`          | Drop duplicate rows by key columns (`keep`: `first` or `last`).     |
| `filter`          | Keep rows matching `column OP value` (`== != > >= < <= contains`).  |
| `fill_missing`    | Replace missing values per column.                                  |
| `rename`          | Rename columns via a map.                                           |
| `select` / `drop` | Keep or remove columns.                                             |
| `case`            | `lower` / `upper` / `title` for string columns.                     |
| `sort`            | Sort by a column (`desc: true` for descending; missing sorts last). |
| `drop_empty_rows` | Remove rows where every value is missing.                           |

```json
[
  {"op": "trim"},
  {"op": "cast", "types": {"id": "int", "age": "int"}},
  {"op": "dedupe", "on": ["id"]},
  {"op": "filter", "where": "plan != 'enterprise'"},
  {"op": "fill_missing", "values": {"city": "unknown"}},
  {"op": "sort", "by": "id"}
]
```

## Schemas

```json
{
  "allow_extra_columns": false,
  "columns": {
    "id":    {"type": "int", "required": true, "unique": true, "min": 1},
    "email": {"type": "string", "required": true,
              "pattern": "^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$"},
    "plan":  {"type": "string", "enum": ["free", "pro", "team"]},
    "signup_date": {"type": "date", "required": true}
  }
}
```

Types: `string`, `int`, `float`, `bool`, `date` (ISO). Rules: `required`,
`unique`, `min`, `max`, `min_length`, `max_length`, `pattern`, `enum`.

## Profiling

`profile` reports, per column: inferred type, missing count/%, unique count,
min/max/mean/median for numeric columns, value-length range and the top 5
most frequent values — as JSON on stdout, optionally as a self-contained
HTML report (`--html`).

## Project layout

```
dataweave/     the package (table, readers, writers, casting,
               transforms, schema, profiler, report, cli)
examples/      a messy customer export + pipeline + schema to try it on
tests/         30 unit/integration tests (stdlib unittest)
docs/          architecture notes and design decisions
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## Roadmap

- YAML pipelines/schemas, Parquet via optional extras
- `join` and `group_by` + aggregation operations
- Streaming mode for files larger than memory
- Data-diff command (compare two datasets row by row)

## License

MIT — © 2026 Marcelo Sampaio. See [LICENSE](LICENSE).

---

**Versão em português:** [README.pt-BR.md](README.pt-BR.md)
