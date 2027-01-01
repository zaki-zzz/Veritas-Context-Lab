"""Does the original winner still lead on every pairing in a second job?"""
import argparse
from fractions import Fraction
import json
from pathlib import Path

from .calibration_audit import require
from .job_overlap import TAGS, aligned
from .matching_guard import certify
from .pairing import EDGES, OPTIONS
from .row_exchanges import _describe, _table, layout


def score_tables(earlier, later):
    """Use one integer unit for both tables before subtracting anything."""
    def table(record):
        return _table(record["reference"], [row[:4] for row in record["pairs"]])
    left, right = table(earlier), table(later)
    unit = max(left[1], right[1])  # both denominators are powers of two

    def scale(scores, denominator):
        return {e: tuple(x * (unit // denominator) for x in scores[e]) for e in EDGES}
    return scale(*left), scale(*right), unit


def scores(table, matching):
    values = [None] * 10
    for i, j in matching:
        values[i], values[j] = table[i, j]
    return values


def lead(table, matching, target):
    row = scores(table, matching)
    return row[target] - max(row[:target] + row[target + 1:])


def minimum(table, target, grid):
    proof = certify([0] * 10, [(i, j, *table[i, j]) for i, j in EDGES], target)
    witness = proof["matching"]
    require(sorted(i for pair in witness for i in pair) == list(OPTIONS), "invalid matching")
    exact = min(lead(table, m, target) for m in grid)
    require(proof["gap"] == exact == lead(table, witness, target), "minimum or witness")
    return exact, witness


def compare(earlier, later):
    grid, _, _, wheel, adjacent = layout()
    s, t, unit = score_tables(earlier, later)
    d = {e: (t[e][0] - s[e][0], t[e][1] - s[e][1]) for e in EDGES}
    initial = grid[adjacent]
    a = max(OPTIONS, key=scores(s, initial).__getitem__)
    b = max(OPTIONS, key=scores(t, initial).__getitem__)
    start, _ = minimum(s, a, grid)
    end, witness = minimum(t, a, grid)  # keep a even when b differs
    feasible, _ = minimum(d, a, grid)
    drift = [(i, x) for e in EDGES for i, x in zip(e, d[e])]
    low = min(x for i, x in drift if i == a)
    high = max(x for i, x in drift if i != a)
    separate, joint = start + low - high, start + feasible
    require(separate <= joint <= end, "invalid lower bound")
    default = lead(t, initial, a)
    rounds = [lead(t, grid[k], a) for k in wheel]
    sampled = min(default, min(rounds))
    require(end <= sampled <= default, "sampled lead")

    def exact(x):
        return str(Fraction(x, unit))

    return dict(first=a, second=b, earlier=exact(start), later=exact(end),
                adjacent=exact(default), with_rounds=exact(sampled),
                wheel_minimum=dict(round=rounds.index(min(rounds)) + 1, lead=exact(min(rounds))),
                separate=exact(separate), joint=exact(joint),
                losses=sum(lead(t, m, a) < 0 for m in grid),
                ties=sum(lead(t, m, a) == 0 for m in grid),
                witness=_describe(witness, a, t, unit))


def summarize(rows):
    cohort = [(i, r) for i, r in rows if Fraction(r["earlier"]) > 0]
    failures = [(i, r) for i, r in cohort if Fraction(r["later"]) <= 0]
    survivors = [r for _, r in cohort if Fraction(r["later"]) > 0]
    return dict(items=len(rows), earlier_positive=len(cohort), retained=len(survivors),
                strict_losses=sum(Fraction(r["later"]) < 0 for _, r in failures),
                tie_only=sum(Fraction(r["later"]) == 0 for _, r in failures),
                same_adjacent=sum(r["first"] == r["second"] for _, r in cohort),
                missed_adjacent=[i for i, r in failures if Fraction(r["adjacent"]) > 0],
                missed_with_rounds=[i for i, r in failures if Fraction(r["with_rounds"]) > 0],
                separate_rejections=sum(Fraction(r["separate"]) <= 0 for r in survivors),
                joint_rejections=sum(Fraction(r["joint"]) <= 0 for r in survivors))


def replay(model, item=None, *, export=None):
    require(item is None or type(item) is int and 1 <= item <= 200, "item outside calibration")
    rows = []
    for i, earlier, later in aligned(model):
        if item is not None and i != item:
            continue
        result = compare(earlier, later)
        if item is not None:
            return dict(model=model, item=i, **result)
        rows.append((i, result))
        if (export is not None and model == "qwen" and Fraction(result["earlier"]) > 0
                and result["first"] == result["second"]):
            s, t, unit = score_tables(earlier, later)
            export.append(dict(item=i, unit=str(unit),
                               edges=[[a, b, *map(str, s[a, b]), *map(str, t[a, b])]
                                      for a, b in EDGES]))
    require(len(rows) == 200, "incomplete calibration")
    return summarize(rows)


def projection(rows):
    _, _, _, fixed, _ = layout()
    data = dict(items=rows, rounds=list(fixed))
    return "const archives = " + json.dumps(data, separators=(",", ":")) + ";\n"


def check():
    rows = []
    result = {model: replay(model, export=rows) for model in TAGS}
    page = Path(__file__).resolve().parents[1] / "transfer-data.js"
    require(page.read_text(encoding="utf8") == projection(rows), "stale margin transfer page")
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--model", choices=TAGS)
    cli.add_argument("--item", type=int)
    args = cli.parse_args()
    if args.item is not None and args.model is None:
        cli.error("--item requires --model")
    result = (replay(args.model, args.item) if args.model
              else check())
    print(json.dumps(result, indent=2))
