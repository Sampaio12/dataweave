"""Readers: load CSV, JSON and JSON Lines files into :class:`Table`."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from .table import Table

SUPPORTED_SUFFIXES = {".csv", ".json", ".jsonl", ".ndjson"}


def read_table(path: str | Path) -> Table:
    """Read *path* into a Table, dispatching on the file extension."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return read_csv(path)
    if suffix == ".json":
        return read_json(path)
    if suffix in {".jsonl", ".ndjson"}:
        return read_json_lines(path)
    raise ValueError(
        f"unsupported input format {suffix!r}; supported: "
        + ", ".join(sorted(SUPPORTED_SUFFIXES))
    )


def read_csv(path: str | Path, delimiter: str = ",") -> Table:
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh, delimiter=delimiter)
        if reader.fieldnames is None:
            return Table([], [])
        rows = []
        for raw in reader:
            rows.append(
                {
                    key: (value if value not in ("", None) else None)
                    for key, value in raw.items()
                    if key is not None
                }
            )
    return Table(list(reader.fieldnames), rows)


def read_json(path: str | Path) -> Table:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, list):
        raise ValueError("JSON input must be an array of objects")
    for item in data:
        if not isinstance(item, dict):
            raise ValueError("JSON input must be an array of objects")
    return Table.from_rows(data)


def read_json_lines(path: str | Path) -> Table:
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid JSON on line {line_no}: {exc}") from exc
            if not isinstance(item, dict):
                raise ValueError(f"line {line_no} is not a JSON object")
            rows.append(item)
    return Table.from_rows(rows)
