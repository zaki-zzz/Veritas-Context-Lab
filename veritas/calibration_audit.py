"""Audit 200 calibration items and fit one cutoff. No model or dataset required."""
import argparse
from fractions import Fraction
from hashlib import sha256
import json
from math import exp, fsum
from pathlib import Path
import re
from statistics import median

from .calibration import MANIFEST_SHA, cohort
from .cohort import SOURCE, digest
from .matching_guard import certify
from .pair_audit import read, validate_pairs
from .cancel_audit import digest as validate_digest
from .words import dump, metadata

TOKENS = "e86c438092cb7e35d543a3f9fa1873c65cda52b53c8d0fdbc9851eccd0436a04"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def validate_plan(plan):
    require(set(plan) == {"env","manifest","source","split","tokens","process"}, "plan fields")
    name = plan["env"]["name"]
    require(name in ("fp","qwen") and dump(plan["env"]) == dump(metadata(name)), "export")
    require(plan["source"] == SOURCE and plan["manifest"] == MANIFEST_SHA and
            plan["split"] == "calibration", "cohort identity")
    require(re.fullmatch("[0-9a-f]{32}", plan["process"]), "process")
    tokens = plan["tokens"]
    require(digest(dump(tokens)) == TOKENS, "token commitment")
    require([s["qid"] for s in tokens] == [q for q,_ in cohort()], "calibration order")


def validate_one(row, stamp, job):
    require(set(row) == {"meta","prefix","cache","before","after","reference",
                         "pairs","repeat","elapsed_ms"}, "record fields")
    require(dump(row["meta"]) == dump(dict(**stamp, process=job)), "item or process")
    require(type(row["elapsed_ms"]) is int and row["elapsed_ms"] > 0, "elapsed time")
    validate_digest(row["prefix"])
    validate_digest(row["cache"])
    validate_pairs(row, stamp["index"])
    require(fsum(map(exp,row["reference"])) <= 1+1e-12, "label probability mass")


def outcome(record, schedules, wheel):
    from proof_case import oracle
    ref = record["reference"]
    edges = [e[:4] for e in record["pairs"]]
    table = {(i,j): {i:Fraction(ref[i])+Fraction(x), j:Fraction(ref[j])+Fraction(y)}
             for i,j,x,y in edges}

    def scores(matching):
        return {v:value for pair in matching for v,value in table[pair].items()}

    initial = scores([(i,i+1) for i in range(0,10,2)])
    order = sorted(range(10), key=lambda v: -initial[v])
    target = order[0]
    gap = initial[target] - initial[order[1]]
    sign = oracle(ref, edges, schedules, target)
    proof = certify(ref, edges, target)
    sample = [scores(m) for m in wheel]
    missed = sign < 0 and all(s[target] == max(s.values()) for s in sample)
    bound = (min(t[target] for t in table.values() if target in t) -
             max(y for t in table.values() for v,y in t.items() if v != target))
    require(bound <= proof["gap"] <= gap, "inconsistent margins")
    return dict(target=target, initial=gap, worst=proof["gap"], missed=missed, bound=bound,
                witness=proof["matching"], rival=proof["rival"])


def fit(outcomes):
    require(len(outcomes) == 200, "threshold requires 200 calibration outcomes")
    losses = [r["initial"] for r in outcomes if r["worst"] < 0]
    cutoff = max(losses, default=None)
    count = None if cutoff is None else sum(r["initial"] <= cutoff for r in outcomes)
    return {"cutoff_exact": None if cutoff is None else str(cutoff),
            "routed_on_calibration": count, "strict_losses": len(losses)}


def audit(plan, rows):
    from proof_case import matchings, round_robin
    validate_plan(plan)
    require(len(rows) == 200, "incomplete calibration")
    schedules = list(matchings(range(10)))
    wheel = round_robin(list(range(10)))
    require(len(set(schedules)) == 945, "schedule coverage")
    results = []
    for stamp, row in zip(plan["tokens"],rows):
        validate_one(row, stamp, plan["process"])
        results.append(outcome(row, schedules, wheel))
    elapsed = sorted(row["elapsed_ms"] for row in rows)
    return dict(export=plan["env"]["name"], items=len(rows), calls=len(rows)*47,
                initial_ties=sum(r["initial"] == 0 for r in results),
                worst_ties=sum(r["worst"] == 0 for r in results),
                missed_by_wheel=sum(r["missed"] for r in results),
                extra_range_abstentions=sum(r["bound"] <= 0 < r["worst"] for r in results),
                elapsed_ms=sum(elapsed), median_ms=median(elapsed), p95_ms=elapsed[189],
                **fit(results))


def load(path):
    if path.is_dir():
        plan = read((path/"plan.json").read_bytes())
        validate_plan(plan)
        files = [path/f"{n:04d}.json" for n in range(1,201)]
        require(set(path.glob("*.json")) == set(files) | {path/"plan.json"} and
                not any(path.glob("*.tmp")), "incomplete or extra files")
        return plan, [read(p.read_bytes()) for p in files]
    head, *data = path.read_bytes().splitlines()
    return read(head), list(map(read,data))


def replay(path, export=None):
    plan, rows = load(path)
    summary = audit(plan, rows)
    raw = ("\n".join(map(dump, [plan,*rows]))+"\n").encode()
    if export is not None:
        with export.open("xb") as stream:
            stream.write(raw)
    return dict(summary, sha256=sha256(raw).hexdigest())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path", type=Path)
    p.add_argument("--export", type=Path)
    args = p.parse_args()
    print(json.dumps(replay(args.path,args.export), sort_keys=True))
