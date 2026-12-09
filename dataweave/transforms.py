"""Pipeline transforms.

A pipeline is a JSON list of steps, each an object with an ``op`` key::

    [
      {"op": "trim"},
      {"op": "cast", "types": {"id": "int", "price": "float"}},
      {"op": "dedupe", "on": ["email"]},
      {"op": "filter", "where": "age >= 18"},
      {"op": "fill_missing", "values": {"city": "unknown"}},
      {"op": "rename", "map": {"nome": "name"}},
      {"op": "select", "columns": ["id", "name"]},
      {"op": "sort", "by": "name"}
    ]

Every step returns a new table and a small stats dict describing what it
did (rows in/out, cells changed, ...), which the CLI prints as a run log.
"""

from __future__ import annotations

import re
from typing import Any

from .casting import cast_value
from .table import Table

OPERATORS = ("==", "!=", ">=", "<=", ">", "<", "contains")


def _parse_literal(text: str) -> Any:
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in {"'", '"'}:
        return text[1:-1]
    lowered = text.lower()
    if lowered in {"true", "false"}:
        return lowered == "true"
    if lowered in {"null", "none"}:
        return None
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        return text


def parse_filter(expression: str) -> tuple[str, str, Any]:
    """Parse ``column OP value`` into (column, operator, literal)."""
    for op in sorted(OPERATORS, key=len, reverse=True):
        token = f" {op} "
        if token in expression:
            column, _, raw = expression.partition(token)
            column = column.strip()
            if not column:
                break
            return column, op, _parse_literal(raw)
    raise ValueError(
        f"cannot parse filter {expression!r}; expected 'column OP value' "
        f"with OP one of {OPERATORS}"
    )


def _matches(value: Any, op: str, target: Any) -> bool:
    if op == "contains":
        return value is not None and str(target) in str(value)
    if value is None or target is None:
        if op == "==":
            return value is target or value == target
        if op == "!=":
            return value != target
        return False
    try:
        if op == "==":
            return value == target
        if op == "!=":
            return value != target
        if op == ">":
            return value > target
        if op == ">=":
            return value >= target
        if op == "<":
            return value < target
        if op == "<=":
            return value <= target
    except TypeError:
        return str(value) == str(target) if op == "==" else False
    raise ValueError(f"unknown operator {op!r}")


# ----------------------------------------------------------------------
# Individual operations: (table, step) -> (table, stats)
# ----------------------------------------------------------------------

def _op_trim(table: Table, step: dict) -> tuple[Table, dict]:
    columns = step.get("columns") or table.columns
    changed = 0
    rows = []
    for row in table.rows:
        new_row = dict(row)
        for col in columns:
            value = new_row.get(col)
            if isinstance(value, str):
                trimmed = " ".join(value.split())
                if trimmed != value:
                    changed += 1
                new_row[col] = trimmed if trimmed else None
        rows.append(new_row)
    return Table(table.columns, rows), {"cells_trimmed": changed}


def _op_cast(table: Table, step: dict) -> tuple[Table, dict]:
    types: dict[str, str] = step["types"]
    failed = 0
    rows = []
    for row in table.rows:
        new_row = dict(row)
        for col, type_name in types.items():
            if col not in table.columns:
                raise KeyError(f"cast: unknown column {col!r}")
            casted, ok = cast_value(new_row.get(col), type_name)
            if not ok:
                failed += 1
            new_row[col] = casted
        rows.append(new_row)
    return Table(table.columns, rows), {"cells_failed_to_cast": failed}


def _op_dedupe(table: Table, step: dict) -> tuple[Table, dict]:
    on = step.get("on") or table.columns
    keep = step.get("keep", "first")
    if keep not in {"first", "last"}:
        raise ValueError("dedupe keep must be 'first' or 'last'")
    seen: dict[tuple, int] = {}
    order: list[int] = []
    for idx, row in enumerate(table.rows):
        key = tuple(row.get(c) for c in on)
        if key not in seen:
            order.append(idx)
        elif keep == "last":
            order.remove(seen[key])
            order.append(idx)
        seen[key] = idx
    rows = [table.rows[i] for i in order]
    return Table(table.columns, rows), {"rows_removed": len(table) - len(rows)}


def _op_filter(table: Table, step: dict) -> tuple[Table, dict]:
    column, op, target = parse_filter(step["where"])
    if column not in table.columns:
        raise KeyError(f"filter: unknown column {column!r}")
    result = table.filter_rows(lambda r: _matches(r.get(column), op, target))
    return result, {"rows_removed": len(table) - len(result)}


def _op_fill_missing(table: Table, step: dict) -> tuple[Table, dict]:
    values: dict[str, Any] = step["values"]
    filled = 0
    rows = []
    for row in table.rows:
        new_row = dict(row)
        for col, fill in values.items():
            if col not in table.columns:
                raise KeyError(f"fill_missing: unknown column {col!r}")
            if new_row.get(col) is None:
                new_row[col] = fill
                filled += 1
        rows.append(new_row)
    return Table(table.columns, rows), {"cells_filled": filled}


def _op_rename(table: Table, step: dict) -> tuple[Table, dict]:
    return table.rename(step["map"]), {"columns_renamed": len(step["map"])}


def _op_select(table: Table, step: dict) -> tuple[Table, dict]:
    return table.select(step["columns"]), {
        "columns_kept": len(step["columns"])
    }


def _op_drop(table: Table, step: dict) -> tuple[Table, dict]:
    return table.drop(step["columns"]), {
        "columns_dropped": len(step["columns"])
    }


def _op_case(table: Table, step: dict) -> tuple[Table, dict]:
    mode = step["mode"]
    if mode not in {"lower", "upper", "title"}:
        raise ValueError("case mode must be lower, upper or title")
    columns = step.get("columns") or table.columns
    changed = 0
    rows = []
    for row in table.rows:
        new_row = dict(row)
        for col in columns:
            value = new_row.get(col)
            if isinstance(value, str):
                new_value = getattr(value, mode if mode != "title" else "title")()
                if new_value != value:
                    changed += 1
                new_row[col] = new_value
        rows.append(new_row)
    return Table(table.columns, rows), {"cells_changed": changed}


def _op_sort(table: Table, step: dict) -> tuple[Table, dict]:
    return table.sort_by(step["by"], reverse=bool(step.get("desc", False))), {}


def _op_drop_empty_rows(table: Table, step: dict) -> tuple[Table, dict]:
    result = table.filter_rows(
        lambda r: any(v is not None and v != "" for v in r.values())
    )
    return result, {"rows_removed": len(table) - len(result)}


OPS = {
    "trim": _op_trim,
    "cast": _op_cast,
    "dedupe": _op_dedupe,
    "filter": _op_filter,
    "fill_missing": _op_fill_missing,
    "rename": _op_rename,
    "select": _op_select,
    "drop": _op_drop,
    "case": _op_case,
    "sort": _op_sort,
    "drop_empty_rows": _op_drop_empty_rows,
}


def run_pipeline(table: Table, steps: list[dict]) -> tuple[Table, list[dict]]:
    """Apply *steps* in order; returns (result table, per-step log)."""
    log: list[dict] = []
    current = table
    for i, step in enumerate(steps):
        op = step.get("op")
        if op not in OPS:
            raise ValueError(
                f"step {i}: unknown op {op!r}; available: {sorted(OPS)}"
            )
        before = len(current)
        current, stats = OPS[op](current, step)
        log.append(
            {"step": i, "op": op, "rows_in": before,
             "rows_out": len(current), **stats}
        )
    return current, log
