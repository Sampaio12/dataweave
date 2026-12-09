"""Writers: export a :class:`Table` to CSV, JSON, JSON Lines or SQLite."""

from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path

from .table import Table


def write_table(table: Table, path: str | Path, table_name: str = "data") -> Path:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        write_csv(table, path)
    elif suffix == ".json":
        write_json(table, path)
    elif suffix in {".jsonl", ".ndjson"}:
        write_json_lines(table, path)
    elif suffix in {".db", ".sqlite", ".sqlite3"}:
        write_sqlite(table, path, table_name=table_name)
    else:
        raise ValueError(f"unsupported output format: {suffix!r}")
    return path


def write_csv(table: Table, path: str | Path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=table.columns)
        writer.writeheader()
        for row in table.rows:
            writer.writerow(
                {k: ("" if v is None else v) for k, v in row.items()}
            )


def write_json(table: Table, path: str | Path) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(table.rows, fh, ensure_ascii=False, indent=2, default=str)


def write_json_lines(table: Table, path: str | Path) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        for row in table.rows:
            fh.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")


def _sqlite_type(values: list) -> str:
    for value in values:
        if value is None:
            continue
        if isinstance(value, bool):
            return "INTEGER"
        if isinstance(value, int):
            return "INTEGER"
        if isinstance(value, float):
            return "REAL"
        return "TEXT"
    return "TEXT"


def write_sqlite(table: Table, path: str | Path, table_name: str = "data") -> None:
    if not table_name.replace("_", "").isalnum():
        raise ValueError(f"invalid SQLite table name: {table_name!r}")
    conn = sqlite3.connect(path)
    try:
        cur = conn.cursor()
        cur.execute(f'DROP TABLE IF EXISTS "{table_name}"')
        cols_sql = ", ".join(
            f'"{col}" {_sqlite_type(table.column(col))}' for col in table.columns
        )
        cur.execute(f'CREATE TABLE "{table_name}" ({cols_sql})')
        placeholders = ", ".join("?" for _ in table.columns)
        cur.executemany(
            f'INSERT INTO "{table_name}" VALUES ({placeholders})',
            [
                tuple(
                    int(row[c]) if isinstance(row[c], bool) else row[c]
                    for c in table.columns
                )
                for row in table.rows
            ],
        )
        conn.commit()
    finally:
        conn.close()
