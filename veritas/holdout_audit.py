"""Audit the frozen comparison rule on the new-seed study."""
import argparse
import json
from itertools import product
from pathlib import Path
import random
import re

from .budget import check, read, reference, write_json
from .holdout import prepare, SEEDS, ORDER, CUTOFF
from .prefill import check_case, LIMIT
from .prefill_audit import BASE as PREVIOUS, prefix, project, compare, FIELDS
from .width import POSITIONS, WIDTHS

BASE = PREVIOUS.parent/"holdout"
WINDOWS = (1, 8, 12, CUTOFF, 32)


def validate_arm(arm):
    check(set(arm) == set(FIELDS) and type(arm["predicted"]) is int and
          all(type(arm[k]) is bool for k in FIELDS[1:]), "wrong fields")
    check(0 < arm["predicted"] <= LIMIT and arm["budget"] == (arm["predicted"] == LIMIT)
          and (arm["budget"] or arm["newline"] or arm["eos"])
          and not (arm["newline"] and arm["eos"]), "invalid stop")


def tally(rows):
    different = [r for r in rows if r["full"]["exact"] != r["split"]["exact"]]
    lost = sum(r["full"]["exact"] for r in different)
    both = sum(r["full"]["exact"] and r["split"]["exact"] for r in rows)
    alerts = {}
    for n in WINDOWS:
        flagged = [r for r in rows if 0 < r["step"] <= n]
        hits = sum(r["full"]["exact"] != r["split"]["exact"] for r in flagged)
        alerts[str(n)] = dict(flagged=len(flagged), caught=hits, missed=len(different)-hits,
                              other=len(flagged)-hits)
    return dict(n=len(rows), both=both, neither=len(rows)-len(different)-both, full_only=lost,
                split_only=len(different)-lost, flips=len(different), alerts=alerts)


def summarize(rows):
    keys = list(product(SEEDS, POSITIONS, WIDTHS))
    random.Random(ORDER).shuffle(keys)
    check(len(rows) == len(keys) == 120, "incomplete pairs")
    seen = set(reference())
    codes = {}
    for r, key in zip(rows, keys):
        check(set(r) == {"sha", "seed", "position", "width", "index", "full", "split",
                         "common_prefix", "step"}, "pair fields")
        check(all(type(r[k]) is int for k in ("seed","position","width","index","step")) and
              (r["seed"], r["position"], r["width"]) == key, "condition order")
        check(0 <= r["index"] < 2048 and
              codes.setdefault((r["seed"], r["width"]), r["index"]) == r["index"], "target index")
        check(re.fullmatch("[0-9a-f]{64}", r["sha"]) and r["sha"] not in seen,
              "duplicate or malformed digest")
        seen.add(r["sha"])
        for arm in ("full", "split"):
            validate_arm(r[arm])
        equal = compare(r["full"], r["split"], r["common_prefix"])
        check(r["step"] == (0 if equal else r["common_prefix"]+1), "first difference")
    def groups(key, values):
        return {str(i): tally([r for r in rows if r[key] == i]) for i in values}

    return dict(total=tally(rows), by_seed=groups("seed", SEEDS),
                by_width=groups("width", WIDTHS), by_position=groups("position", POSITIONS),
                missed=[{k: r[k] for k in ("seed", "position", "width", "step")}
                        for r in rows if r["step"] > CUTOFF and r["full"]["exact"] != r["split"]["exact"]])


def tiles(rows):
    data = [[r["width"], r["step"], int(r["full"]["exact"] != r["split"]["exact"]),
             r["seed"], str(r["width"])+" / "+str(r["position"])] for r in rows]
    return "const fresh="+json.dumps(data, separators=(",", ":"))+";\n"


def verify(base=BASE):
    rows = read(base/"pairs.json")
    result = summarize(rows)
    check((base/"fresh.js").read_text("utf8") == tiles(rows), "plot differs from pairs")
    previous = read(PREVIOUS/"protocol.json")
    previous.pop("conditions")
    check(read(base/"setup.json") == dict(previous, order=ORDER, cutoff=CUTOFF), "changed configuration")
    check(read(base/"summary.json") == result, "summary differs")
    return result


def export(model, raw, out):
    tok, probes, spec = prepare(model)
    check(spec == read(raw/"protocol.json"), "run configuration mismatch")
    schedule = spec.pop("conditions")
    check(len(list(raw.glob("case-*.json"))) == len(schedule) == 240, "case count")
    rows = []
    for i in range(0, 240, 2):
        pair = {}
        for j in (i, i+1):
            m = schedule[j]
            r = read(raw/f"case-{j:03d}.json")
            check_case(r, m, tok, probes[m["sha"]])
            pair[m["first"]] = r
        a, b = pair[246], pair[245]
        check(a["sha"] == b["sha"], "pair mismatch")
        start = prefix(a["token_ids"], b["token_ids"])
        same = a["token_ids"] == b["token_ids"]
        row = {k: a[k] for k in ("sha", "seed", "position", "width", "index")}
        rows.append(dict(row, full=project(a), split=project(b),
                         common_prefix=start, step=0 if same else start+1))
    stats = summarize(rows)
    out.mkdir()
    write_json(out/"setup.json", spec)
    write_json(out/"pairs.json", rows)
    write_json(out/"summary.json", stats)
    (out/"fresh.js").write_bytes(tiles(rows).encode())
    return verify(out)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("model", "raw", "out"):
        cli.add_argument("--"+key, type=Path)
    args = cli.parse_args()
    if any(vars(args).values()) and not all(vars(args).values()):
        cli.error("provide --model, --raw and --out together")
    print((export(args.model, args.raw, args.out) if args.raw else verify())["total"])
