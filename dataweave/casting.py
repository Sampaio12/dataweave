"""Best-effort type casting for values that arrive as strings (e.g. CSV).

Casting never raises for a bad value: it returns ``None`` and records the
failure so callers can count or report unconvertible cells.
"""

from __future__ import annotations

from datetime import date
from typing import Any

TRUE_WORDS = {"true", "yes", "y", "1", "sim"}
FALSE_WORDS = {"false", "no", "n", "0", "nao", "não"}


def cast_value(value: Any, type_name: str) -> tuple[Any, bool]:
    """Return ``(casted, ok)``. ``ok`` is False when conversion failed."""
    if value is None:
        return None, True
    try:
        if type_name == "string":
            return str(value), True
        if type_name == "int":
            if isinstance(value, bool):
                return None, False
            if isinstance(value, float):
                if value.is_integer():
                    return int(value), True
                return None, False
            return int(str(value).strip()), True
        if type_name == "float":
            if isinstance(value, bool):
                return None, False
            return float(str(value).strip().replace(",", ".")), True
        if type_name == "bool":
            if isinstance(value, bool):
                return value, True
            word = str(value).strip().lower()
            if word in TRUE_WORDS:
                return True, True
            if word in FALSE_WORDS:
                return False, True
            return None, False
        if type_name == "date":
            if isinstance(value, date):
                return value.isoformat(), True
            return date.fromisoformat(str(value).strip()).isoformat(), True
    except (ValueError, TypeError):
        return None, False
    raise ValueError(f"unknown type: {type_name!r}")
