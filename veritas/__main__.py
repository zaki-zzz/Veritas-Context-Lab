"""Command-line entry point for python -m veritas."""

import argparse
import json
import math
import sys
from contextlib import nullcontext
from pathlib import Path

from . import __version__
from .client import Client
from .comparison import compare
from .records import Synthetic, load, run_grid, validate
from .report import render


def integers(value, low, high):
    numbers = [int(n) for n in value.split(",")]
    if any(n < low or n > high for n in numbers):
        raise argparse.ArgumentTypeError(f"expected numbers from {low} to {high}")
    if len(set(numbers)) != len(numbers):
        raise argparse.ArgumentTypeError("duplicate grid values")
    return numbers


def parser():
    cli = argparse.ArgumentParser(prog="veritas", description="Probe long-context retrieval.")
    cli.add_argument("--version", action="version", version=__version__)
    commands = cli.add_subparsers(dest="command", required=True)
    live = commands.add_parser("run", help="probe an existing loopback llama.cpp server")
    live.add_argument("--url", default="http://127.0.0.1:8080", help="HTTP loopback origin")
    live.add_argument("--label", required=True, help="run name, e.g. model and build")
    live.add_argument("--timeout", type=float, default=120, help="socket timeout in seconds")
    live.add_argument("--max-output", type=int, default=32, help="output token budget")
    fixture = commands.add_parser("fixture", help="simulate a labelled dataset offline")
    fixture.add_argument("--variant", choices=("baseline", "candidate"), default="baseline")
    for cmd in (live, fixture):
        cmd.add_argument("--lengths", type=lambda x: integers(x, 1, 10000000),
                         default=[1024, 4096], help="input tokens, CSV (1024,4096)")
        cmd.add_argument("--positions", type=lambda x: integers(x, 0, 100),
                         default=[10, 50, 90], help="filler percentages, CSV (10,50,90)")
        cmd.add_argument("--trials", type=int, default=1, help="trials per cell (1)")
        cmd.add_argument("--seed", type=int, default=42, help="deterministic seed (42)")
    check = commands.add_parser("compare", help="compare paired cases and emit JSON")
    check.add_argument("baseline", type=Path)
    check.add_argument("input", type=Path, metavar="candidate")
    report = commands.add_parser("report", help="render accessible standalone HTML")
    report.add_argument("input", type=Path)
    report.add_argument("--baseline", type=Path, help="add paired comparison")
    for cmd in (report, check):
        cmd.add_argument("--tolerance-pct", type=float, default=20,
                         help="per-case timing regression tolerance, percent (20)")
    for cmd in (live, fixture, check, report):
        cmd.add_argument("-o", "--output", type=Path, help="new file (default stdout)")
    return cli


def output(path):
    if path is None:
        return nullcontext(sys.stdout)
    return path.open("x", encoding="utf-8", newline="\n")


def generate(args):
    if args.trials < 1 or not 0 <= args.seed < 2**31:
        raise ValueError("use positive trials and a seed from 0 to 2147483647")
    if args.command == "fixture":
        backend = Synthetic(args.variant)
        label = "SYNTHETIC " + args.variant
        limit = 32
    else:
        backend = Client(args.url, args.timeout)
        label = args.label
        limit = args.max_output
        if not label.strip() or limit < 1:
            raise ValueError("provide a nonempty label and a positive output budget")
    errors = 0
    with output(args.output) as stream:
        for row in run_grid(backend, label, args.lengths, args.positions, args.trials,
                            args.seed, limit):
            validate(row)
            print(json.dumps(row, allow_nan=False, sort_keys=True), file=stream, flush=True)
            if row["error"]:
                print(f'{row["case"]}: {row["error"]}', file=sys.stderr)
                errors += 1
    return 2 if errors else 0


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.command in ("fixture", "run"):
            return generate(args)
        if not math.isfinite(args.tolerance_pct) or args.tolerance_pct < 0:
            raise ValueError("timing tolerance must be finite and nonnegative")
        records = load(args.input)
        result = None
        if args.baseline:
            result = compare(load(args.baseline), records, args.tolerance_pct)
        if args.command == "compare":
            data = json.dumps(result, indent=2, allow_nan=False)
            status = {"pass": 0, "regression": 1, "incomplete": 2}[result["status"]]
        else:
            data = render(records, result)
            status = 0
        with output(args.output) as stream:
            print(data, file=stream)
        return status
    except (ValueError, OSError, OverflowError) as exc:
        print(f"veritas: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
