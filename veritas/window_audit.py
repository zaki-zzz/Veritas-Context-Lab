"""Audit the second statistics-window experiment using public logits summaries."""
import json

from .boundary_audit import pair, require, summarize
from .budget import read
from .family_audit import BASE
from .scale_audit import read as read_rows


def audit(rows):
    expected = read(BASE/"pairs.json")
    require(len(rows) == len(expected) == 120, "wrong number of prompts")
    for ref, row in zip(expected, rows):
        require(set(row) == {"sha", "original", "full", "prefix", "control", "shift"}
                and row["sha"] == ref["sha"], "wrong input or order")
        require(type(row["control"]) is list and len(row["control"]) == 2, "control count")
        for v in [row[k] for k in ("original", "full", "prefix", "shift")] + row["control"]:
            pair(v)
            require(max(v["base"], v["pick"]) < 49152, "unexpected vocabulary ID")
        for key, comparison in zip(("base", "pick"), row["control"]):
            require(comparison["base"] == row["original"][key] and
                    comparison["pick"] == row["full"][key], "control direction")
        require(pair(row["control"][0]) == pair(row["original"]), "control reference")
        require(pair(row["shift"]) == pair(row["full"]) and
                row["shift"]["pick"] == row["prefix"]["base"], "window direction")
        # Equal baseline and variant vectors across graphs imply equal differences.
        if all(v["delta"] == 0 for v in row["control"]):
            require(row["original"] == row["full"], "inconsistent full-window results")
    result = {k: summarize([r[k] for r in rows]) for k in ("original", "full", "prefix", "shift")}
    result["control"] = summarize([c for r in rows for c in r["control"]])
    result["both_top_changes"] = sum(r["original"]["changed"] and r["shift"]["changed"] for r in rows)
    return result


def verify():
    result = audit(read_rows(BASE/"window.jsonl"))
    require(read(BASE/"window-summary.json") == result, "summary mismatch")
    return result


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
