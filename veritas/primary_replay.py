"""Recompute the frozen primary pair. Optional correctness check with pinned answers."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from .calibration_audit import require
from .evaluation_audit import audit
from .heldout import LOCK
from .pair_audit import read
from .words import dump

BASE = LOCK.parent
DIGESTS = {
    "qwen": "423a727dab6e2b319820bb608023804a81dae5a4e3528d5cfaf3e5a62a6e4841",
    "fp": "bbab934d3ef65df5f793e0671321fe66850a4936b4c97eb7f20edeabbe9bf52a",
}


def without_keys(report):
    """Conservation checks only. Correctness needs the source-backed path."""
    result = deepcopy(report)
    require(report["run"] == "primary" and len(report["tests"]) == 5, "primary pair required")
    for model, expected in DIGESTS.items():
        stats = result[model]
        require(stats["archive_sha256"] == expected and stats["items"] == 1000
                and stats["calls"] == 57000, "primary receipt")
        policies = stats["policies"]
        baseline = policies["adjacent"]["correct"]
        for name, values in policies.items():
            correct, gained, lost = (values.pop(k) for k in ("correct", "gained", "lost"))
            require(all(type(x) is int and 0 <= x <= 1000 for x in (correct, gained, lost))
                    and correct == baseline + gained - lost and lost <= baseline
                    and gained <= 1000 - baseline and gained + lost <= values["route"],
                    "incorrect answer totals")
            require(name != "adjacent" or gained == lost == 0, "baseline transitions")
    return result


def verify_results(stored, actual, keyed):
    unkeyed = without_keys(stored)
    require(dump(actual) == dump(stored if keyed else unkeyed), "primary replay mismatch")
    return unkeyed


def replay(source=None):
    stored = read((BASE / "primary-summary.json").read_bytes())
    actual = audit(BASE / "primary-qwen.jsonl", BASE / "primary-fp.jsonl", source)
    result = verify_results(stored, actual, source is not None)
    return actual if source is not None else result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", type=Path, help="pinned MMLU-Pro Parquet")
    args = cli.parse_args()
    print(json.dumps(replay(args.source), sort_keys=True, indent=2))
    if args.source is not None:
        print("Source-backed primary pair verified.")
    else:
        print("Score replay verified. Use --source to verify answer transitions.")
