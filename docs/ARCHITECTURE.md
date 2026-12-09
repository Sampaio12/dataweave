# Architecture

DataWeave is a small, layered pipeline. Every stage works on one shared
abstraction — the `Table` — so stages compose freely and stay testable in
isolation.

```
            ┌──────────┐   ┌────────────┐   ┌───────────┐   ┌──────────┐
  CSV ─────►│          │   │            │   │           │   │          ├──► CSV
  JSON ────►│ readers  ├──►│ transforms ├──►│ validate  ├──►│ writers  ├──► JSON
  JSONL ───►│          │   │ (pipeline) │   │ (schema)  │   │          ├──► JSONL
            └──────────┘   └────────────┘   └───────────┘   │          ├──► SQLite
                  │                                         └──────────┘
                  └──────────────► profiler ──► HTML / JSON report
```

## Modules

| Module          | Responsibility                                             |
|-----------------|------------------------------------------------------------|
| `table.py`      | Ordered rows + columns; pure structural operations.        |
| `readers.py`    | CSV / JSON / JSONL → `Table`. Empty CSV cells become `None`.|
| `writers.py`    | `Table` → CSV / JSON / JSONL / SQLite (types inferred).    |
| `casting.py`    | String → typed value conversion that never raises.         |
| `transforms.py` | The pipeline engine: 11 declarative operations + run log.  |
| `schema.py`     | Declarative validation; returns a structured issue list.   |
| `profiler.py`   | Per-column statistics (missing, unique, mean, top values). |
| `report.py`     | Self-contained HTML rendering of a profile.                |
| `cli.py`        | argparse front-end: `profile`, `validate`, `run`.          |

## Design decisions

- **Zero dependencies.** Everything is Python's standard library, so the
  tool runs anywhere Python ≥ 3.10 runs and is trivial to audit.
- **Missing is `None`.** One representation of "no value" across all
  formats; writers map it back to each format's convention.
- **Casting never raises.** A bad cell becomes `None` and is counted in the
  step log, so one dirty row never kills a long cleaning job.
- **Validation reports, never mutates.** `validate` returns every issue it
  finds (row, column, rule, message) instead of failing on the first one.
- **Pipelines are data.** A pipeline is a JSON list, so it can be versioned,
  reviewed and reused — the same idea as infrastructure-as-code, applied to
  data cleaning.
