"""Check both physical row orders of every two-candidate call."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import product
from pathlib import Path
from uuid import uuid4

from . import calibration_audit, smol_calibration
from .calibration import MANIFEST_SHA, inputs
from .calibration_audit import require, validate_one
from .cohort import SOURCE
from .cpu_repeat import FLAGS, cpu
from .matching_guard import certify, certify_ordered
from .pair_audit import read
from .pairing import EDGES, schedules
from .row_exchanges import _table
from .words import dump

MODELS = ("qwen", "fp", "smol")


def check_plan(plan, name):
    require(name in MODELS and plan["model"] == name and plan["env"]["name"] == name,
            "model mismatch")
    require(plan["schema"] == "ordered-pairs/1", "protocol")
    info = plan["cpu"]
    require(set(info) == {"model", "flags"} and type(info["model"]) is str and
            0 < len(info["model"]) <= 180 and info["model"].isprintable() and
            info["flags"] == sorted(FLAGS.intersection(info["flags"])), "CPU metadata")
    core = {k: v for k, v in plan.items() if k not in ("model", "schema", "cpu")}
    validator = smol_calibration if name == "smol" else calibration_audit
    validator.validate_plan(core)


def check_row(block, stamp, process):
    require(set(block) == {"forward", "reverse"}, "both orientations required")
    a, b = block["forward"], block["reverse"]
    for row in (a, b):
        validate_one(row, stamp, process)
    for key in ("prefix", "cache", "reference", "before", "after"):
        require(dump(a[key]) == dump(b[key]), "prefix or cache changed")
    seen = {}
    for row in (a, b):
        for i, j, x, y, h, g in row["pairs"]:
            require(type(i) is type(j) is int and seen.setdefault(h, x) == x
                    and seen.setdefault(g, y) == y, "inconsistent edge or score digest")


def _integer_tables(ref, forward, reverse):
    a, u = _table(ref, forward)
    b, v = _table(ref, reverse)
    unit = max(u, v)
    scaled = {e: (x * (unit//u), y * (unit//u)) for e, (x, y) in a.items()}
    scaled.update({(j, i): (y * (unit//v), x * (unit//v)) for (i, j), (x, y) in b.items()})
    return scaled, unit


def _check_witness(result, table, unit):
    scores = {}
    for edge in result["matching"]:
        require(edge in table and not set(edge).intersection(scores), "invalid witness")
        scores.update(zip(edge, table[edge]))
    t, u = result["candidate"], result["rival"]
    require(len(scores) == 10 and u != t and scores[u] == max(v for i, v in scores.items() if i != t)
            and Fraction(scores[t] - scores[u], unit) == result["gap"], "witness gap")


def _enumerate(table, unit, target):
    """Reuse a reversed pair only when both aligned scores agree exactly."""
    base = best = None
    checked = 0
    directions = {e: (e,) if table[e] == table[e[::-1]][::-1] else (e, e[::-1]) for e in EDGES}
    for m in schedules(fixed=False):
        weight = 1 << sum(len(directions[e]) == 1 for e in m)
        for count, edges in enumerate(product(*(directions[e] for e in m))):
            values = [None] * 10
            for i, j in edges:
                values[i], values[j] = table[i, j]
            gap = values[target] - max(values[:target] + values[target+1:])
            if count == 0:
                base = gap if base is None else min(base, gap)
            best = gap if best is None else min(best, gap)
            checked += weight
    require(checked == 30240, "orientation coverage")
    return Fraction(base, unit), Fraction(best, unit)


def analyze(ref, forward, reverse):
    """Both arrays are aligned to candidate IDs, even for physically reversed calls."""
    table, unit = _integer_tables(ref, forward, reverse)
    baseline = certify(ref, forward)
    ordered = certify_ordered(ref, forward + [[j, i, y, x] for i, j, x, y in reverse],
                              baseline["candidate"])
    for result in (baseline, ordered):
        _check_witness(result, table, unit)
    a, b = baseline["gap"], ordered["gap"]
    require((a, b) == _enumerate(table, unit, baseline["candidate"]) and b <= a,
            "ordered minimum differs from enumeration")
    return dict(target=baseline["candidate"], fixed=str(a), ordered=str(b),
                changed_minimum=b < a, fixed_loss=a < 0, ordered_loss=b < 0,
                fixed_zero=a == 0, ordered_zero=b == 0, new_loss=b < 0 <= a,
                witness=ordered["matching"], rival=ordered["rival"])


def controls():
    ref = [-3.] * 10
    base = [[i, j, -1. if i == 0 else -4., -4.] for i, j in EDGES]
    reverse = [row[:] for row in base]
    reverse[8][2:] = [-4., -0.5]  # Only the JA call beats A.
    reversal = analyze(ref, base, reverse)
    forward = [row[:] for row in base]
    forward[0][2:] = [-2., -3.]
    reverse = [row[:] for row in forward]
    reverse[0][2:] = [-0.25, -0.5]
    coupled = analyze(ref, forward, reverse)
    return dict(synthetic=True, schedules_per_table=30240, reversal=reversal, coupled=coupled)


def inspect(block):
    a, b = block["forward"], block["reverse"]
    result = analyze(a["reference"], [e[:4] for e in a["pairs"]], [e[:4] for e in b["pairs"]])
    pairs = list(zip(a["pairs"], b["pairs"], strict=True))
    result.update(index=a["meta"]["index"],
                  changed_scores=sum(x[2:4] != y[2:4] for x, y in pairs),
                  changed_logits=sum(x[4:] != y[4:] for x, y in pairs))
    return result


def verify(path, name, item=None):
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    header, *rows = raw.splitlines()
    plan = read(header)
    check_plan(plan, name)
    require(len(rows) == len(plan["tokens"]) == 200, "need 200 rows")
    counted = Counter()
    selected = None
    for stamp, line in zip(plan["tokens"], rows, strict=True):
        block = read(line)
        check_row(block, stamp, plan["process"])
        info = inspect(block)
        for field in ("changed_scores", "changed_logits", "changed_minimum",
                      "fixed_loss", "ordered_loss", "fixed_zero", "ordered_zero", "new_loss"):
            counted[field] += int(info[field])
        counted["items_with_score_change"] += int(info["changed_scores"] != 0)
        counted["items_with_logit_change"] += int(info["changed_logits"] != 0)
        if stamp["index"] == item:
            selected = info
    require(item is None or selected is not None, "invalid item")
    return dict(model=name, cpu=plan["cpu"], archive_sha256=sha256(raw).hexdigest(),
                items=len(rows), pairs=9000, calls=18600, schedules_per_item=30240,
                counts=counted, selected=selected)


def collect(name, root, source, output):
    from .pair_run import setup
    from .slot_run import measure

    require(not output.exists(), "expected fresh output")
    env, _, tok, decode = setup(name, root)
    rows = inputs(source, tok)
    process = uuid4().hex
    plan = dict(schema="ordered-pairs/1", model=name, cpu=cpu(), env=env, process=process,
                source=SOURCE, manifest=MANIFEST_SHA, split="calibration",
                tokens=[stamp for stamp, _ in rows])
    check_plan(plan, name)
    with output.open("xb") as f:
        f.write((dump(plan) + "\n").encode())
        for stamp, tokens in rows:
            if (output.parent / "STOP").exists():
                raise SystemExit("stopped between items")
            block = measure(decode, tokens, dict(**stamp, process=process))
            check_row(block, stamp, process)
            f.write((dump(block) + "\n").encode())
            f.flush()
            if stamp["index"] == 1 or stamp["index"] % 10 == 0:
                print("Validated", stamp["index"], "of 200", flush=True)
    require(cpu() == plan["cpu"], "CPU metadata changed")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode", required=True)
    modes.add_parser("demo")
    run = modes.add_parser("collect")
    check = modes.add_parser("verify")
    for parser in (run, check):
        parser.add_argument("--model", required=True, choices=MODELS)
    for name in ("root", "source", "output"):
        run.add_argument("--" + name, type=Path, required=True)
    check.add_argument("archive", type=Path)
    check.add_argument("--item", type=int)
    args = cli.parse_args()
    if args.mode == "collect":
        collect(args.model, args.root, args.source, args.output)
    elif args.mode == "verify":
        print(dump(verify(args.archive, args.model, args.item)))
    else:
        print(dump(controls()))


if __name__ == "__main__":
    main()
