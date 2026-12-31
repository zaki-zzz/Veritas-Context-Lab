"""Audit one-sided paired decisions across recorded ten-option layouts."""
import argparse
from collections import Counter
import csv
from fractions import Fraction
from functools import lru_cache
from itertools import combinations
import json
from math import comb
from pathlib import Path

from .calibration_audit import require
from .calibration import cohort
from .cohort import MANIFEST
from .evaluation_audit import answers
from .pair_audit import read
from .pairing import schedules
from .row_exchanges import _table
from .solo_reachability import archive

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "evidence" / "paired-threshold.json"
GRID = schedules(fixed=False)


@lru_cache(maxsize=8192, typed=True)
def pvalue(b, c):
    """Inclusive conditional tail. A zero-disagreement table never rejects."""
    if any(type(v) is not int or v < 0 for v in (b, c)) or b + c > 1000:
        raise ValueError("expected discordant counts from the 1,000-item archive")
    n = b + c
    return Fraction(sum(comb(n, k) for k in range(c + 1)), 1 << n)


def reject(b, c):
    p = pvalue(b, c)
    return 20 * p.numerator < p.denominator


def spelling(index):
    return " ".join(chr(65 + a) + chr(65 + b) for a, b in GRID[index])


def reconstruct(source):
    """Rejoin the frozen evaluation cohort. Only subject totals leave this function."""
    keys = answers(source)
    ids = [i for i, _ in cohort("evaluation")]
    with MANIFEST.open(encoding="utf-8") as f:
        topics = {int(r["question_id"]): r["category"] for r in csv.DictReader(f, delimiter="\t")}
    names = sorted({topics[i] for i in ids})
    groups = [names.index(topics[i]) for i in ids]
    outcomes = {}
    for model in ("fp", "qwen"):
        entries = []
        for index, (qid, raw) in enumerate(zip(ids, archive(model), strict=True), start=1):
            table = read(raw)["table"]
            require(table["meta"]["index"] == index and table["meta"]["qid"] == qid,
                    "question order")
            scores, _ = _table(table["reference"], [x[:4] for x in table["pairs"]])
            # Encode the earlier-label tie break below the least significant score bit.
            best = {edge: max(x * 10 - edge[0], y * 10 - edge[1])
                    for edge, (x, y) in scores.items()}
            winners = bytes((-max(best[e] for e in row)) % 10 for row in GRID)
            require(type(keys[qid]) is int and 0 <= keys[qid] < 10, "answer key")
            entries.append(winners)
        outcomes[model] = entries
    cells = [[[0, 0] for _ in GRID] for name in names]
    fp_correct = [0] * len(names)
    for i, qid in enumerate(ids):
        fp = outcomes["fp"][i]
        require(len(set(fp)) == 1, "baseline winner must be fixed across layouts")
        g = groups[i]
        ok = fp[0] == keys[qid]
        fp_correct[g] += ok
        for cell, label in zip(cells[g], outcomes["qwen"][i], strict=True):
            if (label == keys[qid]) != ok:
                cell[int(not ok)] += 1
    return dict(subjects=names, sizes=[groups.count(i) for i in range(len(names))],
                fp=fp_correct, cells=cells)


def changes():
    """Replace any two pairs by either alternative partition of their four labels."""
    index = {row: i for i, row in enumerate(GRID)}
    for start, row in enumerate(GRID):
        for a, b in combinations(row, 2):
            keep = set(row) - {a, b}
            for x, y in (b, b[::-1]):
                left = tuple(sorted((a[0], x)))
                right = tuple(sorted((a[1], y)))
                end = index[tuple(sorted(keep | {left, right}))]
                same_rows = {a[0], b[0]} == {left[0], right[0]}
                yield start, end, same_rows


def validate(data):
    names, sizes, fp, cells = (data[k] for k in ("subjects", "sizes", "fp", "cells"))
    require(len(names) == 14 and names == sorted(set(names)) and sum(sizes) == 1000, "cohort")
    for name, n, success, group in zip(names, sizes, fp, cells, strict=True):
        require(isinstance(name, str) and type(n) is int and type(success) is int
                and 0 <= success <= n and len(group) == len(GRID), "subject coverage")
        for b, c in group:
            require(type(b) is int and type(c) is int and 0 <= b <= success and 0 <= c <= n - success,
                    "infeasible count")


def show(data, common, override=None):
    rows = data["cells"]
    idx = [common] * len(rows)
    if override:
        idx[override[0]] = override[1]
    b, c = map(sum, zip(*(row[i] for row, i in zip(rows, idx))))
    correct = sum(data["fp"])
    return dict(fp=correct, int8=correct - b + c, both=correct-b, b=b, c=c,
                neither=1000-correct-c, p=f"{float(pvalue(b, c)):.12g}", reject=reject(b, c))


def compare(data, cases=None):
    validate(data)
    groups = data["cells"]
    base = [show(data, i) for i in range(len(GRID))]
    stats = [Counter(), Counter()]
    found = [set(), set()]
    examples = [None, None]
    for start, end, fixed in changes():
        ref = base[start]
        for s, row in enumerate(groups):
            b = ref["b"] + row[end][0] - row[start][0]
            c = ref["c"] + row[end][1] - row[start][1]
            equal = b-c == ref["b"]-ref["c"]
            changed = ref["reject"] != reject(b, c)
            if cases is not None and changed and equal:
                cases.append([start, s, end])
            for k in range(1 + fixed):
                stats[k]["comparisons"] += 1
                stats[k]["same_scores"] += int(equal)
                stats[k]["changes"] += int(changed)
                if changed and equal:
                    stats[k]["same_scores_changed"] += 1
                    found[k].add(start)
                    key = abs(b+c-ref["b"]-ref["c"]), start, s, end
                    if examples[k] is None or examples[k] > key:
                        examples[k] = key
    out = dict(shared_rejections=sum(r["reject"] for r in base), shared=len(base))
    for k, key in enumerate(("all", "fixed_rows")):
        result = dict(stats[k], origins=len(found[k]), example=None)
        if examples[k] is not None:
            jump, i, s, j = examples[k]
            result["example"] = dict(discordance_change=jump, subject=data["subjects"][s],
                                     start=i, end=j, before_pairs=spelling(i), after_pairs=spelling(j),
                                     before=base[i], after=show(data, i, (s, j)))
        out[key] = result
    return out


def replay(source=None):
    data = json.loads(DATA.read_bytes())
    if source is not None:
        require(data == reconstruct(source), "aggregates differ from source")
    cases = []
    report = compare(data, cases)
    page = (BASE / "threshold.html").read_text(encoding="utf-8")
    marker = "const {grid, names, paths, examples, sizes} = "
    require(page.count(marker) == 1, "expected one aggregate table")
    records, _ = json.JSONDecoder().raw_decode(page.split(marker)[1])
    require(records["grid"] == data["cells"] and records["names"] == data["subjects"]
            and records["sizes"] == data["sizes"] and sum(data["fp"]) == 159,
            "viewer input mismatch")
    require(records["paths"] == [spelling(i).split() for i in range(len(GRID))]
            and sorted(records["examples"]) == sorted(cases), "viewer selections")
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", type=Path, help="also verify counts against the pinned test Parquet")
    args = cli.parse_args()
    print(json.dumps(replay(args.source), indent=2))
    print("Source-backed comparison verified." if args.source else
          "Aggregate replay only. Use --source with the pinned Parquet to check correctness.")
