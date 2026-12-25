"""Fresh-seed check of a 14-token comparison rule from the earlier paired study."""
import argparse
from pathlib import Path
import random

from .budget import rebuild, initialize, read, write_json, check
from .prefill import check_case, decode, plan
from .width import prompts

ORDER = 251214
SEEDS = range(2001, 2021)
CUTOFF = 14


def prepare(model):
    tokenizer, previous = rebuild(model)
    old_answers = {p.expected for p in previous.values()}
    rows, probes = [], {}

    def encode(text, special):
        return tokenizer.encode(text, add_special_tokens=special).ids

    for seed in SEEDS:
        for (pos, width), (index, p, _) in prompts(encode, seed):
            check(p.digest not in previous and p.digest not in probes, "repeated input")
            check(p.expected not in old_answers, "previous target")
            rows.append(dict(seed=seed, position=pos, width=width, index=index, sha=p.digest))
            probes[p.digest] = p
    check(len(rows) == 120 and len({p.expected for p in probes.values()}) == 60, "design")
    random.Random(ORDER).shuffle(rows)
    design = plan()
    design.update(order=ORDER, cutoff=CUTOFF, conditions=[
        dict(r, first=first, limit=32) for i, r in enumerate(rows)
        for first in ((246, 245) if i % 2 == 0 else (245, 246))])
    return tokenizer, probes, design


def collect(model, root):
    tok, probes, design = prepare(model)
    root.mkdir(exist_ok=True)
    config = root/"protocol.json"
    if config.exists():
        check(read(config) == design, "changed protocol")
    else:
        check(not any(root.iterdir()), "expected empty output")
        write_json(config, design)
    session = None
    for i, m in enumerate(design["conditions"]):
        if (root/"STOP").exists():
            break
        p = probes[m["sha"]]
        path = root/f"case-{i:03}.json"
        if path.exists():
            check_case(read(path), m, tok, p)
            continue
        if session is None:
            session = initialize(model)
        row = dict(m, **decode(session, tok, p, m["first"]))
        check_case(row, m, tok, p)
        write_json(path, row)
        if i % 12 == 11:
            print(i+1, "of 240", flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--model", type=Path, required=True)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    collect(args.model, args.out)
