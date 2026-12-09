"""Command line interface.

Subcommands:

* ``dataweave profile INPUT [--html report.html] [--json profile.json]``
* ``dataweave validate INPUT --schema schema.json [--report report.json]``
* ``dataweave run INPUT --pipeline pipeline.json --out cleaned.csv
  [--schema schema.json] [--report validation.json]``

Exit codes: 0 = success, 1 = validation found issues, 2 = usage/IO error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .profiler import profile
from .readers import read_table
from .report import render_html
from .schema import load_schema, validate
from .transforms import run_pipeline
from .writers import write_table


def _load_json(path: str):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def cmd_profile(args) -> int:
    table = read_table(args.input)
    data = profile(table)
    print(json.dumps(data, indent=2, ensure_ascii=False, default=str))
    if args.json:
        Path(args.json).write_text(
            json.dumps(data, indent=2, ensure_ascii=False, default=str),
            encoding="utf-8",
        )
    if args.html:
        Path(args.html).write_text(
            render_html(data, title=f"DataWeave Profile — {Path(args.input).name}"),
            encoding="utf-8",
        )
    return 0


def cmd_validate(args) -> int:
    table = read_table(args.input)
    schema = load_schema(args.schema)
    report = validate(table, schema)
    payload = report.to_dict()
    print(json.dumps(payload, indent=2, ensure_ascii=False, default=str))
    if args.report:
        Path(args.report).write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    return 0 if report.ok else 1


def cmd_run(args) -> int:
    table = read_table(args.input)
    steps = _load_json(args.pipeline)
    if not isinstance(steps, list):
        raise ValueError("pipeline file must contain a JSON list of steps")
    result, log = run_pipeline(table, steps)
    for entry in log:
        extras = {k: v for k, v in entry.items()
                  if k not in {"step", "op", "rows_in", "rows_out"}}
        extra_text = " ".join(f"{k}={v}" for k, v in extras.items())
        print(
            f"[{entry['step']}] {entry['op']}: "
            f"{entry['rows_in']} -> {entry['rows_out']} rows {extra_text}".rstrip()
        )
    write_table(result, args.out)
    print(f"wrote {len(result)} rows x {len(result.columns)} columns to {args.out}")

    if args.schema:
        schema = load_schema(args.schema)
        report = validate(result, schema)
        print(
            f"validation: {'OK' if report.ok else 'FAILED'} "
            f"({report.error_count} issue(s) in {report.rows_checked} rows)"
        )
        if args.report:
            Path(args.report).write_text(
                json.dumps(report.to_dict(), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        if not report.ok:
            for issue in report.issues[:20]:
                print(f"  - {issue.message}", file=sys.stderr)
            return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dataweave",
        description="Clean, validate and profile tabular data "
                    "(CSV / JSON / JSONL / SQLite) from the command line.",
    )
    parser.add_argument("--version", action="version",
                        version=f"dataweave {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_profile = sub.add_parser("profile", help="profile a dataset")
    p_profile.add_argument("input")
    p_profile.add_argument("--html", help="also write an HTML report")
    p_profile.add_argument("--json", help="also write the profile as JSON")
    p_profile.set_defaults(func=cmd_profile)

    p_validate = sub.add_parser("validate", help="validate against a schema")
    p_validate.add_argument("input")
    p_validate.add_argument("--schema", required=True)
    p_validate.add_argument("--report", help="write the report as JSON")
    p_validate.set_defaults(func=cmd_validate)

    p_run = sub.add_parser("run", help="run a cleaning pipeline")
    p_run.add_argument("input")
    p_run.add_argument("--pipeline", required=True)
    p_run.add_argument("--out", required=True)
    p_run.add_argument("--schema", help="validate the result against a schema")
    p_run.add_argument("--report", help="write the validation report as JSON")
    p_run.set_defaults(func=cmd_run)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
