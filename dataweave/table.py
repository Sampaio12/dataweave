"""Core in-memory table abstraction used by every DataWeave stage.

A :class:`Table` is an ordered list of row dictionaries plus an ordered
list of column names.  It is intentionally small and dependency-free so
pipelines stay easy to reason about and to test.
"""

from __future__ import annotations

from typing import Any, Iterable, Iterator


class Table:
    """A minimal, immutable-by-convention table of rows."""

    def __init__(self, columns: list[str], rows: Iterable[dict[str, Any]]):
        self.columns: list[str] = list(columns)
        self.rows: list[dict[str, Any]] = [
            {col: row.get(col) for col in self.columns} for row in rows
        ]

    # ------------------------------------------------------------------
    # Constructors / basics
    # ------------------------------------------------------------------
    @classmethod
    def from_rows(cls, rows: Iterable[dict[str, Any]]) -> "Table":
        rows = list(rows)
        columns: list[str] = []
        for row in rows:
            for key in row:
                if key not in columns:
                    columns.append(key)
        return cls(columns, rows)

    def __len__(self) -> int:
        return len(self.rows)

    def __iter__(self) -> Iterator[dict[str, Any]]:
        return iter(self.rows)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Table):
            return NotImplemented
        return self.columns == other.columns and self.rows == other.rows

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"Table(columns={self.columns!r}, rows={len(self.rows)})"

    # ------------------------------------------------------------------
    # Access helpers
    # ------------------------------------------------------------------
    def column(self, name: str) -> list[Any]:
        if name not in self.columns:
            raise KeyError(f"unknown column: {name!r}")
        return [row[name] for row in self.rows]

    def copy(self) -> "Table":
        return Table(self.columns, [dict(row) for row in self.rows])

    def head(self, n: int = 5) -> "Table":
        return Table(self.columns, self.rows[:n])

    # ------------------------------------------------------------------
    # Structural transforms (pure: they return new tables)
    # ------------------------------------------------------------------
    def select(self, columns: list[str]) -> "Table":
        missing = [c for c in columns if c not in self.columns]
        if missing:
            raise KeyError(f"unknown columns: {missing}")
        return Table(columns, self.rows)

    def drop(self, columns: list[str]) -> "Table":
        keep = [c for c in self.columns if c not in columns]
        return Table(keep, self.rows)

    def rename(self, mapping: dict[str, str]) -> "Table":
        new_columns = [mapping.get(c, c) for c in self.columns]
        if len(set(new_columns)) != len(new_columns):
            raise ValueError("rename would create duplicate column names")
        rows = [
            {mapping.get(col, col): row[col] for col in self.columns}
            for row in self.rows
        ]
        return Table(new_columns, rows)

    def add_column(self, name: str, values: list[Any]) -> "Table":
        if name in self.columns:
            raise ValueError(f"column already exists: {name!r}")
        if len(values) != len(self.rows):
            raise ValueError("values length does not match row count")
        rows = []
        for row, value in zip(self.rows, values):
            new_row = dict(row)
            new_row[name] = value
            rows.append(new_row)
        return Table(self.columns + [name], rows)

    def filter_rows(self, predicate) -> "Table":
        return Table(self.columns, [r for r in self.rows if predicate(r)])

    def sort_by(self, column: str, reverse: bool = False) -> "Table":
        if column not in self.columns:
            raise KeyError(f"unknown column: {column!r}")
        # None sorts last in ascending order without comparing to values.
        rows = sorted(
            self.rows,
            key=lambda r: (r[column] is None, r[column]),
            reverse=reverse,
        )
        return Table(self.columns, rows)
