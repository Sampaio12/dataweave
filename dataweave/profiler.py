"""Dataset profiling: per-column statistics for a quick quality overview."""

from __future__ import annotations

import statistics
from collections import Counter
from typing import Any

from .table import Table


def _infer_type(values: list[Any]) -> str:
    present = [v for v in values if v is not None]
    if not present:
        return "empty"
    if all(isinstance(v, bool) for v in present):
        return "bool"
    if all(isinstance(v, int) and not isinstance(v, bool) for v in present):
        return "int"
    if all(isinstance(v, (int, float)) and not isinstance(v, bool)
           for v in present):
        return "float"
    if all(isinstance(v, str) for v in present):
        return "string"
    return "mixed"


def profile_column(values: list[Any], top_n: int = 5) -> dict[str, Any]:
    total = len(values)
    present = [v for v in values if v is not None]
    missing = total - len(present)
    info: dict[str, Any] = {
        "type": _infer_type(values),
        "count": total,
        "missing": missing,
        "missing_pct": round(100.0 * missing / total, 2) if total else 0.0,
        "unique": len(set(present)),
    }
    numbers = [v for v in present
               if isinstance(v, (int, float)) and not isinstance(v, bool)]
    if numbers and len(numbers) == len(present):
        info.update(
            {
                "min": min(numbers),
                "max": max(numbers),
                "mean": round(statistics.fmean(numbers), 4),
                "median": statistics.median(numbers),
            }
        )
    if present:
        counter = Counter(present)
        info["top_values"] = [
            {"value": value, "count": count}
            for value, count in counter.most_common(top_n)
        ]
        lengths = [len(str(v)) for v in present]
        info["min_length"] = min(lengths)
        info["max_length"] = max(lengths)
    return info


def profile(table: Table) -> dict[str, Any]:
    return {
        "rows": len(table),
        "columns": len(table.columns),
        "duplicate_rows": len(table) - len(
            {tuple(row[c] for c in table.columns) for row in table.rows}
        ),
        "column_profiles": {
            col: profile_column(table.column(col)) for col in table.columns
        },
    }
