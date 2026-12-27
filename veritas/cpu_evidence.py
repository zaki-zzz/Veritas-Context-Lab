"""Summarize all matched comparisons from the fixed two-lane run."""
from collections import Counter
from hashlib import sha256
import json

from .calibration_audit import require
from .cpu_repeat import PLAN, history, read, verify
from .llama_integration import ROOT


def totals(rows):
    keys = ("scores_changed", "prefix_changed", "cache_changed", "adjacent_changed",
            "changed_winners", "changed_reference", "changed_conditionals")
    return dict(comparisons=len(rows), **{k: sum(row[k] for row in rows) for k in keys})


def summarize(result, prior):
    require(set(result["lanes"]) == {"1", "2"} and len(result["between"]) == 20,
            "both lanes required")
    known = {row[k]["sha256"]: k for row in prior for k in ("smoke", "calibration")}
    require(len(known) == 4, "historical score signatures")
    lanes = {}
    for key, lane in result["lanes"].items():
        matches = {}
        ties = 0
        for (setting, order), observations in zip(PLAN, lane["outcomes"], strict=True):
            for letter, row in zip(order, observations, strict=True):
                group = matches.setdefault(setting + "-" + letter, Counter())
                group[known.get(row["sha256"], "unmatched")] += 1
                group["winner_" + chr(65 + row["winner"])] += 1
                ties += row["top_ties"]
        counts = {name: totals(rows) for name, rows in lane["contrasts"].items()}
        lanes[key] = dict(cpu=lane["cpu"], comparisons=counts, scores=matches,
                          top_ties=ties, control_errors=lane["controls"])
    return dict(lanes=lanes, between=totals(result["between"]))


def replay():
    provenance = read((ROOT / "cpu-run.json").read_bytes())
    items = provenance["artifacts"]
    require(len(items) == 2, "need two artifacts")
    receipts = []
    for lane, entry in enumerate(items, 1):
        raw = (ROOT / f"cpu-repeat-{lane}.json").read_bytes().replace(b"\r\n", b"\n")
        require(entry["lane"] == lane and sha256(raw).hexdigest() == entry["sha256"], "receipt hash")
        data = read(raw)
        require(data["lane"] == lane, "wrong lane")
        receipts.append(data)
    return summarize(verify(*receipts), history())


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2, sort_keys=True))
