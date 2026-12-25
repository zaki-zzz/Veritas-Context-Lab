"""Follow-up controls on the twelve calibration prompts, selected after calibration."""
import argparse
import json
from pathlib import Path

from .boundary_probe import compare, design, score
from .budget import rebuild
from .scale_probe import models, ARMS


def inputs(tokens):
    ids = list(tokens)
    if len(ids) != 246 or ids[230:] == [0]*16:
        raise ValueError("unexpected sequence")
    inside = ids.copy()
    inside[229] = int(ids[229] == 0)
    return dict(base=ids, constant=ids[:230]+[0]*16, inside=inside)


def collect(folder, probe, out):
    _, prompts = rebuild(folder)
    sessions = models(folder, probe)
    with out.open("x", encoding="utf8") as f:
        for key, _, calibration in design(prompts):
            if not calibration:
                continue
            variants = inputs(prompts[key].tokens)
            values = {arm: {k: score(sessions[arm], ids, 246, 229) for k, ids in variants.items()}
                      for arm in ARMS}
            row = dict(sha=key)
            for arm, v in values.items():
                row[arm] = {k: compare(v["base"], v[k]) for k in ("constant", "inside")}
            row["sham"] = {k: compare(values["original"][k], values["full"][k]) for k in variants}
            f.write(json.dumps(row, separators=(",", ":")) + "\n")
            f.flush()
            print(row["prefix"]["constant"]["delta"], row["prefix"]["inside"]["delta"], flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for option in ("model", "probe", "out"):
        cli.add_argument("--"+option, type=Path, required=True)
    args = cli.parse_args()
    collect(args.model, args.probe, args.out)
