"""Recompute every public boundary summary from individual paired observations."""
from collections import Counter
import json
import math
from pathlib import Path
from statistics import median

from .boundary_probe import ARTIFACTS, CUTS, MODES, design

BASE = Path(__file__).resolve().parents[1]/"results"/"boundary"


def require(ok, text):
    if not ok:
        raise ValueError(text)


def pair(a):
    require(type(a) is dict and set(a) == {"delta", "margin", "changed", "base", "pick"}, "pair fields")
    for field in ("delta", "margin"):
        x = a[field]
        require(type(x) in (int, float) and math.isfinite(x) and x >= 0, "invalid magnitude")
    require(all(type(a[x]) is int and 0 <= a[x] < 151936 for x in ("base", "pick")), "token range")
    require(a["changed"] is (a["base"] != a["pick"]), "token disagreement")
    if a["changed"]:
        require(a["delta"] > 0 and a["margin"] <= 2*a["delta"], "impossible flip")
    return a["base"], a["margin"]


def summarize(rows):
    return dict(n=len(rows), changed=sum(a["changed"] for a in rows),
                nonzero=sum(a["delta"] > 0 for a in rows),
                median_delta=median(a["delta"] for a in rows),
                max_delta=max(a["delta"] for a in rows))


def audit(mode, rows, earlier):
    require(mode in MODES, "unknown mode")
    kind, setting = mode.split("-")
    suffix = setting == "suffix"
    threads = 5 if suffix else int(setting)
    schedule = [v for v in design(earlier) if v[2] or not suffix]
    require(len(earlier) == 120 and len(rows) == len(schedule), "incomplete input grid")
    cuts = [str(c) for c in CUTS]
    labels = ["same", "reverse", "copy"] if suffix else cuts
    metrics = {k: [] for k in labels}
    repeats = []
    changes = Counter()
    transitions = Counter()
    for row, (key, order, repeat) in zip(rows, schedule):
        require(isinstance(row, dict) and {"model", "ort", "threads"} <= row.keys(), "missing metadata")
        require(row["model"] == ARTIFACTS[kind][1] and row["ort"] == "1.32.0" and
                type(row["threads"]) is int and row["threads"] == threads, "unexpected execution")
        expected = {"model", "ort", "threads"}
        if suffix:
            require(row.get("index") == 229 and row.get("sha") == key, "suffix setup")
            expected.update(["index", "sha", *labels])
            values = row
        else:
            require(row.get("prompt") == key and row.get("order") == order, "order or prompt")
            expected.update(["prompt", "order", "comparisons"])
            values = row.get("comparisons")
            require(isinstance(values, dict) and set(values) == set(cuts), "incomplete schedule")
            if repeat:
                expected.add("repeat")
                require("repeat" in row, "missing repeat")
                repeats.append(row["repeat"])
                require(pair(row["repeat"]) == pair(values["245"]), "repeat baseline")
        require(set(row) == expected, "unexpected record fields")
        require(len({pair(values[k]) for k in labels}) == 1, "baseline changed within row")
        for k in labels:
            metrics[k].append(values[k])
        if not suffix:
            changes["".join("1" if values[k]["changed"] else "0" for k in cuts)] += 1
            if mode == "q-5":
                prior = earlier[key]
                require(values["245"]["changed"] == (prior["common_prefix"] == 0),
                        "mismatch with prior first decision")
                event = ("different" if values["245"]["changed"] else "same")
                transitions[event + ("_score_flip" if prior["full"]["exact"] != prior["split"]["exact"]
                                     else "_same_score")] += 1
    out = {k: summarize(v) for k, v in metrics.items()}
    if not suffix:
        out.update(repeat=summarize(repeats), patterns=dict(sorted(changes.items())))
    if transitions:
        out["earlier_score"] = dict(sorted(transitions.items()))
    return out


def replay(previous, width, records):
    """Join public records by digest, then recover when alerts first fire."""
    require(len(width) == 120, "width map")
    data = []
    space = 0
    for r in previous:
        key = r["sha"]
        cap = r["common_prefix"]
        equal = r["full"]["predicted"] == r["split"]["predicted"] == cap
        flip = r["full"]["exact"] != r["split"]["exact"]
        require(0 <= cap <= min(r[k]["predicted"] for k in ("full", "split")), "prefix")
        require(not equal or not flip, "identical sequences cannot flip")
        require(width[key] in (8, 10, 12), "answer width")
        if flip and cap and records[key]["comparisons"]["245"]["base"] == 220:
            space += 1
        data.append([width[key], 0 if equal else cap+1, int(flip)])
    counts = {}
    for step in range(1, 33):
        found = [flip for _, n, flip in data if 0 < n <= step]
        counts[str(step)] = dict(flagged=len(found), score_flips=sum(found))
    return data, dict(by_step=counts, flips_after_initial_space=space)


def compute(base=BASE):
    previous = json.loads((base.parent/"prefill"/"pairs.json").read_bytes())
    earlier = {r["sha"]: r for r in previous}
    require(len(previous) == len(earlier) == 120, "prior sample")
    results = {}
    rows = {}
    for mode in MODES:
        records = [json.loads(line) for line in (base/(mode+".jsonl")).read_bytes().splitlines()]
        results[mode] = audit(mode, records, earlier)
        rows[mode] = records
    def picks(row):
        c = row["comparisons"]
        return (c["245"]["base"], *(c[str(k)]["pick"] for k in CUTS))
    results["same_picks_across_threads"] = sum(picks(a) == picks(b)
        for a, b in zip(rows["q-5"], rows["q-1"]))
    width = {x["sha"]: x["width"] for x in json.loads((base.parent/"width"/"pairs.json").read_bytes())}
    plotted, results["replay"] = replay(previous, width, {r["prompt"]:r for r in rows["q-5"]})
    encoded = "const records=" + json.dumps(plotted, separators=(",", ":")) + ";"
    require((base/"records.js").read_text("utf8").strip() == encoded, "chart disagreement")
    return results


def verify(base=BASE):
    stats = compute(base)
    require(stats == json.loads((base/"summary.json").read_bytes()), "summary disagreement")
    return stats


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
