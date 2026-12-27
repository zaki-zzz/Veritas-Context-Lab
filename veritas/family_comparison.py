"""Pair the two quantized calibration runs by question, without fitting anything."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

from . import calibration_audit as qwen
from . import smol_calibration as smol
from .calibration_audit import require
from .choice_coverage import check_counts
from .matching_guard import certify
from .pair_audit import read
from .words import dump

ROOT = smol.COMMITMENT.parent


def flags(row, wheel):
    ref = row["reference"]
    pairs = [p[:4] for p in row["pairs"]]
    proof = certify(ref, pairs)
    if proof["gap"] >= 0:
        return False, False
    target = proof["candidate"]
    scores = {(i, j): ((i, Fraction(ref[i]) + Fraction(x)), (j, Fraction(ref[j]) + Fraction(y)))
              for i, j, x, y in pairs}
    for matching in wheel:
        table = dict(endpoint for edge in matching for endpoint in scores[edge])
        if table[target] < max(table.values()):
            return True, False
    return True, True


def overlap(left, right, wheel):
    """left = Qwen, right = Smol. A miss counts only against an actual loss."""
    ids = [row["meta"]["qid"] for row in left]
    require(ids and len(set(ids)) == len(ids)
            and ids == [row["meta"]["qid"] for row in right], "unpaired IDs")
    counts = {key: dict(both=0, qwen_only=0, smol_only=0, neither=0)
              for key in ("strict_losses", "missed_by_wheel")}
    for first, second in zip(left, right):
        for table, x, y in zip(counts.values(), flags(first, wheel), flags(second, wheel)):
            category = ("neither", "smol_only", "qwen_only", "both")[2 * x + y]
            table[category] += 1
    return counts


def replay(source=None):
    from proof_case import round_robin

    plan, left = qwen.load(ROOT / "calibration-int8.jsonl")
    qwen.validate_plan(plan)
    require(plan["env"]["name"] == "qwen" and len(left) == 200, "expected Qwen INT8")
    for stamp, row in zip(plan["tokens"], left):
        qwen.validate_one(row, stamp, plan["process"])
    archive = ROOT / "calibration-smol.jsonl"
    _, right = smol.verified_rows(archive)
    result = smol.verify(archive, source)
    stored = read((ROOT / "smol-summary.json").read_bytes())
    check_counts(stored["correctness"], result["choices"])
    if source is None:
        stored.pop("correctness")
    require(dump(result) == dump(stored), "Smol calibration summary mismatch")
    paired = overlap(left, right, round_robin(list(range(10))))
    for metric, table in paired.items():
        require(table["both"] + table["smol_only"] == result[metric], "inconsistent Smol counts")
        require(sum(table.values()) == 200, "incomplete comparison")
    return dict(smol=result, paired=paired)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", type=Path, help="pinned MMLU-Pro Parquet")
    args = cli.parse_args()
    print(json.dumps(replay(args.source), sort_keys=True, indent=2))
    if args.source is not None:
        print("Source-backed Smol calibration counts verified.")
