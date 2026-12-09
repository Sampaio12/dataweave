"""Declarative schema validation.

A schema is a JSON object describing the expected columns::

    {
      "columns": {
        "id":    {"type": "int", "required": true, "unique": true, "min": 1},
        "email": {"type": "string", "required": true,
                  "pattern": "^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$"},
        "plan":  {"type": "string", "enum": ["free", "pro", "team"]},
        "signup": {"type": "date"}
      },
      "allow_extra_columns": false
    }

Supported types: ``string``, ``int``, ``float``, ``bool``, ``date``
(ISO ``YYYY-MM-DD``).  Supported rules: ``required``, ``unique``, ``min``,
``max``, ``min_length``, ``max_length``, ``pattern`` (regex, strings only)
and ``enum``.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from .table import Table

TYPES = {"string", "int", "float", "bool", "date"}


@dataclass
class Issue:
    row: int | None  # 0-based row index, or None for table-level issues
    column: str
    rule: str
    message: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "row": self.row,
            "column": self.column,
            "rule": self.rule,
            "message": self.message,
        }


@dataclass
class ValidationReport:
    issues: list[Issue] = field(default_factory=list)
    rows_checked: int = 0

    @property
    def ok(self) -> bool:
        return not self.issues

    @property
    def error_count(self) -> int:
        return len(self.issues)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "rows_checked": self.rows_checked,
            "error_count": self.error_count,
            "issues": [i.to_dict() for i in self.issues],
        }


def load_schema(path: str | Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as fh:
        schema = json.load(fh)
    if not isinstance(schema, dict) or "columns" not in schema:
        raise ValueError("schema must be a JSON object with a 'columns' key")
    for name, spec in schema["columns"].items():
        if spec.get("type", "string") not in TYPES:
            raise ValueError(f"column {name!r}: unknown type {spec.get('type')!r}")
    return schema


def _type_ok(value: Any, type_name: str) -> bool:
    if type_name == "string":
        return isinstance(value, str)
    if type_name == "int":
        return isinstance(value, int) and not isinstance(value, bool)
    if type_name == "float":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if type_name == "bool":
        return isinstance(value, bool)
    if type_name == "date":
        if isinstance(value, date):
            return True
        if isinstance(value, str):
            try:
                date.fromisoformat(value)
                return True
            except ValueError:
                return False
        return False
    return False


def validate(table: Table, schema: dict[str, Any]) -> ValidationReport:
    report = ValidationReport(rows_checked=len(table))
    specs: dict[str, dict[str, Any]] = schema["columns"]
    allow_extra = schema.get("allow_extra_columns", True)

    for name in specs:
        if specs[name].get("required") and name not in table.columns:
            report.issues.append(
                Issue(None, name, "missing_column",
                      f"required column {name!r} is missing")
            )
    if not allow_extra:
        for col in table.columns:
            if col not in specs:
                report.issues.append(
                    Issue(None, col, "extra_column",
                          f"column {col!r} is not declared in the schema")
                )

    seen: dict[str, dict[Any, int]] = {name: {} for name in specs}

    for idx, row in enumerate(table.rows):
        for name, spec in specs.items():
            if name not in table.columns:
                continue
            value = row.get(name)
            type_name = spec.get("type", "string")

            if value is None:
                if spec.get("required"):
                    report.issues.append(
                        Issue(idx, name, "required",
                              f"row {idx}: {name!r} is required but empty")
                    )
                continue

            if not _type_ok(value, type_name):
                report.issues.append(
                    Issue(idx, name, "type",
                          f"row {idx}: {name!r} expected {type_name}, "
                          f"got {type(value).__name__} ({value!r})")
                )
                continue

            if spec.get("unique"):
                bucket = seen[name]
                if value in bucket:
                    report.issues.append(
                        Issue(idx, name, "unique",
                              f"row {idx}: duplicate value {value!r} "
                              f"(first seen at row {bucket[value]})")
                    )
                else:
                    bucket[value] = idx

            if "enum" in spec and value not in spec["enum"]:
                report.issues.append(
                    Issue(idx, name, "enum",
                          f"row {idx}: {value!r} not in {spec['enum']}")
                )
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                if "min" in spec and value < spec["min"]:
                    report.issues.append(
                        Issue(idx, name, "min",
                              f"row {idx}: {value} < min {spec['min']}")
                    )
                if "max" in spec and value > spec["max"]:
                    report.issues.append(
                        Issue(idx, name, "max",
                              f"row {idx}: {value} > max {spec['max']}")
                    )
            if isinstance(value, str):
                if "min_length" in spec and len(value) < spec["min_length"]:
                    report.issues.append(
                        Issue(idx, name, "min_length",
                              f"row {idx}: shorter than {spec['min_length']} chars")
                    )
                if "max_length" in spec and len(value) > spec["max_length"]:
                    report.issues.append(
                        Issue(idx, name, "max_length",
                              f"row {idx}: longer than {spec['max_length']} chars")
                    )
                if "pattern" in spec and not re.search(spec["pattern"], value):
                    report.issues.append(
                        Issue(idx, name, "pattern",
                              f"row {idx}: {value!r} does not match "
                              f"pattern {spec['pattern']!r}")
                    )
    return report
