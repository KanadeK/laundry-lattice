"""Command-line entry point for Laundry Lattice."""

from __future__ import annotations

import argparse
import os
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from laundry_lattice import __version__
from laundry_lattice.model import InputError, PlanInput, load_plan_text
from laundry_lattice.reporting import ReportFormat, render_report
from laundry_lattice.solver import solve

_MAX_INPUT_BYTES = 1_000_000


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="laundry-lattice",
        description="Plan the fewest washer-compatible laundry loads from explicit constraints.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    plan = subparsers.add_parser("plan", help="compute and render an exact load plan")
    plan.add_argument("input", type=Path, help="UTF-8 JSON input document")
    plan.add_argument(
        "--format",
        choices=("terminal", "json", "markdown"),
        default="terminal",
        dest="report_format",
    )
    plan.add_argument("--output", type=Path, help="write the report atomically to this path")

    validate = subparsers.add_parser("validate", help="validate the input schema without planning")
    validate.add_argument("input", type=Path, help="UTF-8 JSON input document")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        plan_input = _load_input(args.input)
        if args.command == "validate":
            print(f"VALID programs={len(plan_input.programs)} garments={len(plan_input.garments)}")
            return 0

        output = cast(Path | None, args.output)
        if output is not None and output.resolve() == args.input.resolve():
            raise InputError("output path must differ from input path")
        result = solve(plan_input)
        rendered = render_report(result, cast(ReportFormat, args.report_format))
        if output is None:
            sys.stdout.write(rendered)
        else:
            _write_atomic(output, rendered)
            print(f"WROTE {output}")
        return 0 if result.is_complete else 1
    except (InputError, OSError, UnicodeDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


def _load_input(path: Path) -> PlanInput:
    if path.stat().st_size > _MAX_INPUT_BYTES:
        raise InputError(f"input exceeds {_MAX_INPUT_BYTES} bytes")
    raw = path.read_bytes().decode("utf-8")
    return load_plan_text(raw)


def _write_atomic(path: Path, content: str) -> None:
    parent = path.parent
    if not parent.is_dir():
        raise InputError(f"output directory does not exist: {parent}")
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            prefix=".laundry-lattice-",
            suffix=".tmp",
            dir=parent,
            delete=False,
        ) as temporary:
            temporary.write(content)
            temporary.flush()
            os.fsync(temporary.fileno())
            temporary_path = Path(temporary.name)
        os.replace(temporary_path, path)
        temporary_path = None
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
