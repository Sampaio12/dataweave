"""Render a profiling result as a single self-contained HTML report."""

from __future__ import annotations

import html
from typing import Any


def _fmt(value: Any) -> str:
    return html.escape(str(value))


def render_html(profile_data: dict[str, Any], title: str = "DataWeave Profile") -> str:
    parts: list[str] = [
        "<!DOCTYPE html>",
        '<html lang="en"><head><meta charset="utf-8">',
        f"<title>{_fmt(title)}</title>",
        "<style>",
        "body{font-family:system-ui,Arial,sans-serif;margin:2rem;color:#1c2733}",
        "table{border-collapse:collapse;width:100%;margin-bottom:2rem}",
        "th,td{border:1px solid #d0d7de;padding:.4rem .6rem;text-align:left}",
        "th{background:#f6f8fa} code{background:#f6f8fa;padding:.1rem .3rem}",
        ".cards{display:flex;gap:1rem;margin-bottom:1.5rem}",
        ".card{border:1px solid #d0d7de;border-radius:8px;padding:1rem 1.4rem}",
        ".card b{font-size:1.6rem;display:block}",
        "</style></head><body>",
        f"<h1>{_fmt(title)}</h1>",
        '<div class="cards">',
        f'<div class="card">Rows<b>{profile_data["rows"]}</b></div>',
        f'<div class="card">Columns<b>{profile_data["columns"]}</b></div>',
        f'<div class="card">Duplicate rows<b>{profile_data["duplicate_rows"]}</b></div>',
        "</div>",
    ]
    for col, info in profile_data["column_profiles"].items():
        parts.append(f"<h2><code>{_fmt(col)}</code> — {_fmt(info['type'])}</h2>")
        rows = [
            ("Missing", f"{info['missing']} ({info['missing_pct']}%)"),
            ("Unique values", info["unique"]),
        ]
        if "mean" in info:
            rows += [
                ("Min", info["min"]),
                ("Max", info["max"]),
                ("Mean", info["mean"]),
                ("Median", info["median"]),
            ]
        if "min_length" in info:
            rows.append(
                ("Value length", f"{info['min_length']}–{info['max_length']}")
            )
        parts.append("<table>")
        for key, value in rows:
            parts.append(
                f"<tr><th>{_fmt(key)}</th><td>{_fmt(value)}</td></tr>"
            )
        parts.append("</table>")
        if info.get("top_values"):
            tops = ", ".join(
                f"{_fmt(t['value'])} ({t['count']})" for t in info["top_values"]
            )
            parts.append(f"<p>Top values: {tops}</p>")
    parts.append("</body></html>")
    return "\n".join(parts)
