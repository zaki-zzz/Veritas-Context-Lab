"""Can two archived jobs agree after independent partner changes?"""
import argparse
from collections import Counter
import json
from pathlib import Path

from .adjacent_precision import endpoint
from .calibration_audit import require, validate_one
from .choice_coverage import enumerate_choices
from .orientation import check_plan, check_row
from .pair_audit import read
from .row_exchanges import layout

TAGS = {"qwen": "int8", "fp": "fp32", "smol": "smol"}


def reconcile(old, new, adjacent):
    """Return the first pair of witness indices using the fewest edited jobs."""
    a, b = old[adjacent], new[adjacent]
    shared = set(old).intersection(new)
    if not shared:
        return "disjoint", None
    if a == b:
        return "already", (adjacent, adjacent)
    if b in shared:
        return "one_job", (old.index(b), adjacent)
    if a in shared:
        return "one_job", (adjacent, new.index(a))
    target = min(shared)
    return "both_jobs", (old.index(target), new.index(target))


def analyze(earlier, later):
    grid, _, _, _, adjacent = layout()
    def winners(row):
        values, ties = enumerate_choices(row["reference"], [e[:4] for e in row["pairs"]], grid)
        require(not ties, "observed top tie")
        return values

    old, new = winners(earlier), winners(later)
    category, idx = reconcile(old, new, adjacent)
    witness = None
    if idx is not None:
        i, j = idx
        require(old[i] == new[j], "witness disagreement")
        witness = dict(winner=old[i], earlier=grid[i], later=grid[j])
    # Mix the two archived terms by label, never by position in a raw edge list.
    label = endpoint(dict(earlier, reference=later["reference"]))["top"]
    newline = endpoint(dict(later, reference=earlier["reference"]))["top"]
    require(len(label) == len(newline) == 1, "mixed top tie")
    b = new[adjacent]
    substitution = ("neither", "label_only", "newline_only", "both")[
        (label[0] == b) + 2 * (newline[0] == b)]
    return dict(earlier=sorted(set(old)), later=sorted(set(new)),
                adjacent=[old[adjacent], b], category=category, witness=witness,
                matching_agreements=sum(i == j for i, j in zip(old, new, strict=True)),
                label_substitution=label[0], newline_substitution=newline[0],
                recovers_later=substitution if old[adjacent] != b else None)


def aligned(model):
    """Yield validated rows in cohort order, keeping the smaller index first."""
    root = Path(__file__).resolve().parents[1] / "evidence"
    def load(filename):
        first, *rows = (root / filename).read_bytes().splitlines()
        return read(first), rows

    a, old = load(f"calibration-{TAGS[model]}.jsonl")
    b, new = load(f"ordered-{model}.jsonl")
    check_plan(b, model)
    require(len(old) == len(new) == 200, "incomplete job")
    core = {k: v for k, v in b.items() if k not in ("model", "schema", "cpu")}
    require(a["process"] != b["process"] and dict(a, process=b["process"]) == core,
            "unmatched historical jobs")
    for stamp, left, right in zip(b["tokens"], old, new, strict=True):
        baseline, block = read(left), read(right)
        validate_one(baseline, stamp, a["process"])
        check_row(block, stamp, b["process"])
        yield stamp["index"], baseline, block["forward"]


def replay(model, item=None):
    require(item is None or 1 <= item <= 200, "item outside calibration")
    counts = Counter(dict.fromkeys(("already", "disjoint", "one_job", "both_jobs"), 0))
    recovery = Counter(dict.fromkeys(("label_only", "newline_only", "both", "neither"), 0))
    for index, baseline, forward in aligned(model):
        result = analyze(baseline, forward)
        if index == item:
            return dict(model=model, index=item, **result)
        counts[result["category"]] += 1
        counts["different_singletons"] += (result["category"] == "disjoint" and
                                            len(result["earlier"]) == len(result["later"]) == 1)
        counts["some_same_matching"] += result["matching_agreements"] > 0
        if result["recovers_later"]:
            recovery[result["recovers_later"]] += 1
    require(sum(recovery.values()) + counts["already"] == 200, "incomplete job comparison")
    return dict(counts=counts, single_substitutions=recovery)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("model", choices=TAGS)
    cli.add_argument("--item", type=int)
    args = cli.parse_args()
    print(json.dumps(replay(args.model, args.item), indent=2))
