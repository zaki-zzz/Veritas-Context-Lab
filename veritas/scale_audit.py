"""Rebuild the statistics-window results. No graph or inference library required."""
import argparse
import json
from pathlib import Path

from .boundary_audit import BASE as BOUNDARY, require, pair, summarize
from .scale_probe import ARMS, PROBE_SHA, ARTIFACTS

BASE = BOUNDARY.parent/"scale"
MAIN = ("same", "reverse", "copy")
EXTRA = ("constant", "inside")


def read(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def validate(row, names, reference=None):
    for arm in ARMS:
        require(set(row[arm]) == set(names), "incomplete comparisons")
        require(len({pair(v) for v in row[arm].values()}) == 1, "inconsistent baseline")
        if reference:
            require(pair(row[arm]["inside"]) == pair(reference[arm]["same"]), "control reference")
    require(set(row["sham"]) == {"base", *names}, "sham variants")
    for name, value in row["sham"].items():
        pair(value)
        for arm, end in (("original", "base"), ("full", "pick")):
            ref = row[arm][names[0]]["base"] if name == "base" else row[arm][name]["pick"]
            require(value[end] == ref, "sham token")
    require(pair(row["sham"]["base"]) == pair(row["original"][names[0]]), "sham reference")
    if all(v["delta"] == 0 for v in row["sham"].values()):
        require(row["full"] == row["original"], "identical vectors but unequal summaries")


def describe(rows, names):
    out = {arm: {name: summarize([r[arm][name] for r in rows]) for name in names}
           for arm in ARMS}
    out["sham"] = summarize([v for r in rows for v in r["sham"].values()])
    if "shift" in rows[0]:
        out["shift"] = summarize([r["shift"] for r in rows])
    return out


def audit(config, rows, controls, boundary=BOUNDARY):
    require(config == dict(ort="1.32.0", numpy="2.5.5", tokenizers="1.0.1",
                           threads=5, model=ARTIFACTS["q"][1], graph=PROBE_SHA), "setup")
    keys = [r["prompt"] for r in read(boundary/"q-5.jsonl")]
    previous = read(boundary/"q-suffix.jsonl")
    require(len(rows) == len(keys) == len(set(keys)) == 120 and
            len(previous) == len(controls) == 12, "incomplete cohort")
    for i, (row, key) in enumerate(zip(rows, keys)):
        require(set(row) == {"sha", "calibration", "reversed", *ARMS, "shift", "sham"}, "fields")
        cal = i % 10 == 0
        rev = bool((i//10 if cal else i-i//10) % 2)
        require(row["sha"] == key and row["calibration"] is cal and row["reversed"] is rev,
                "prompt, stratum or order")
        validate(row, MAIN)
        require(pair(row["shift"]) == pair(row["full"]["same"]) and
                row["shift"]["pick"] == row["prefix"]["same"]["base"], "shift baseline")
        if cal:
            old = previous[i//10]
            require(key == old["sha"] and all(old[k] == row["original"][k] for k in MAIN),
                    "calibration disagreement")
            c = controls[i//10]
            require(set(c) == {"sha", *ARMS, "sham"} and c["sha"] == key, "control fields or order")
            validate(c, EXTRA, row)
    return dict(calibration=describe(rows[::10], MAIN),
                extension=describe([r for r in rows if not r["calibration"]], MAIN),
                pooled=describe(rows, MAIN), followup=describe(controls, EXTRA))


def verify(root=BASE):
    report = audit(json.loads((root/"setup.json").read_bytes()),
                   read(root/"observations.jsonl"), read(root/"controls.jsonl"))
    require(report == json.loads((root/"summary.json").read_bytes()), "scale summary mismatch")
    return report


def export(raw, out):
    config = json.loads((raw/"setup.json").read_bytes())
    rows = [json.loads((raw/f"case-{i:03d}.json").read_bytes()) for i in range(120)]
    controls = read(raw/"controls.jsonl")
    report = audit(config, rows, controls)
    out.mkdir()
    for name, data in (("observations", rows), ("controls", controls)):
        (out/(name+".jsonl")).write_bytes(b"".join(
            (json.dumps(r, separators=(",", ":"))+"\n").encode() for r in data))
    for name, data in (("setup", config), ("summary", report)):
        (out/(name+".json")).write_bytes((json.dumps(data, indent=2)+"\n").encode())
    return verify(out)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--raw", type=Path)
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    if bool(args.raw) != bool(args.out):
        cli.error("provide both --raw and --out for export")
    print(json.dumps(export(args.raw, args.out) if args.raw else verify(), indent=2))
