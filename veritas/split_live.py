"""Selected Qwen split checks. Only 'collect' needs a model and inference packages."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from math import exp, fsum
from pathlib import Path
import re
from uuid import uuid4

from . import heldout as h
from .calibration_audit import require, validate_digest
from .split_guard import by_pairs, PAIRED, SPLIT
from .words import dump, metadata

PRIMARY = h.ROOT / "evidence" / "primary-qwen.jsonl"
ARCHIVE = "423a727dab6e2b319820bb608023804a81dae5a4e3528d5cfaf3e5a62a6e4841"
LOCK = "363610305b5705d723f02e27ae6b4bbd69aeb97ff2c94736f84dbe0f7dcd2583"
ITEMS = (270, 271, 272, 415, 416, 417)
ORDER = {1: "PMSSMP", 2: "SMPPMS"}
LABELS = tuple(range(10))
ADJACENT = [(i, i+1) for i in range(0, 10, 2)]
LAYOUTS = {
    "P": PAIRED,
    "M": SPLIT,
    "S": [(i,) for i in LABELS],
}


def order(lane):
    require(type(lane) is int and lane in ORDER, "lane")
    return ITEMS if lane == 1 else ITEMS[::-1]


def historical():
    h.lock()
    require(h.normalized(h.LOCK) == LOCK, "heldout lock")
    raw = PRIMARY.read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == ARCHIVE, "historical archive")
    lines = raw.splitlines()
    plan = h.read(lines[0])
    h.validate_plan(plan)
    rows = {i: h.read(lines[i]) for i in ITEMS}
    for i, row in rows.items():
        h.validate(row, plan["tokens"][i-1], plan["process"])
    return plan, rows


def header(lane, process):
    return dict(version=1, lane=lane, process=process, env=metadata("qwen"),
                source=h.SOURCE, lock=LOCK, archive=ARCHIVE, tokens=h.EVAL_TOKENS)


def identity(index, step, name):
    return dict(index=index, step=step, name=name, blocks=[list(b) for b in LAYOUTS[name]])


def measure_layout(run, tokens, index, step, name):
    import numpy as np
    x, state = run(tokens["prompt"] + tokens["common"], save=True)
    require(np.isfinite(x[-1]).all(), "nonfinite prefix logits")
    ref = h.logp(x[-1], tokens["words"])
    prefix = h.tensor_digest(x[-1])
    del x
    cache = h.cache_digest(state)
    twins = {k: np.repeat(v, 2, axis=0) for k, v in state.items()} if name != "S" else {}
    before = h.cache_digest(twins)
    logp, logits = [None]*10, [None]*10
    for block in LAYOUTS[name]:
        words = [tokens["words"][i] for i in block]
        if len(block) == 1:
            outputs, _ = run(words, past=state)
        else:
            batch, _ = run([[word] for word in words], past=twins, batched=True)
            outputs = batch[:, 0]
        require(len(outputs) == len(block) and np.isfinite(outputs).all(), "invalid logits")
        for i, vector in zip(block, outputs):
            logp[i] = h.logp(vector, [tokens["newline"]])[0]
            logits[i] = h.tensor_digest(vector)
    require(h.cache_digest(state) == cache and h.cache_digest(twins) == before, "cache changed")
    return dict(**identity(index, step, name), prefix=prefix, cache=cache,
                reference=ref, logp=logp, logits=logits)


def collect(lane, model, source, path):
    indices = order(lane)
    require(not path.exists(), "new output path required")
    plan, _ = historical()
    env, _, tokenizer, run = h.setup("qwen", model)
    require(env == metadata("qwen"), "wrong model")
    rows = h.inputs(source, tokenizer, "evaluation")
    require(dump([stamp for stamp, _ in rows]) == dump(plan["tokens"]), "token commitment")
    process = uuid4().hex
    items = []
    for index in indices:
        stamp, tokens = rows[index-1]
        calls = 0

        def counted(*args, **kwargs):
            nonlocal calls
            calls += 1
            return run(*args, **kwargs)

        live = h.measure(counted, tokens, stamp, process)
        require(calls == 57, "full table call count")
        layouts = [measure_layout(counted, tokens, index, step, name)
                   for step, name in enumerate(ORDER[lane])]
        require(calls == 105, "per-item call count")
        items.append(dict(live=live, layouts=layouts, calls=calls))
    data = dict(**header(lane, process), items=items)
    receipt = dict(data=data, sha256=h.digest(dump(data)))
    with path.open("xb") as out:
        out.write((dump(receipt) + "\n").encode("ascii"))


def validate_layout(frame, index, step, name):
    expected = identity(index, step, name)
    require(set(frame) == set(expected) | {"prefix", "cache", "reference", "logp", "logits"},
            "layout fields")
    require(dump({k: frame[k] for k in expected}) == dump(expected), "layout order")
    validate_digest(frame["prefix"])
    validate_digest(frame["cache"])
    h.probabilities(frame["reference"], 10)
    require(fsum(map(exp, frame["reference"])) <= 1 + 1e-12, "label mass")
    h.probabilities(frame["logp"], 10)
    keys = frame["logits"]
    require(type(keys) is list and len(keys) == 10, "output digests")
    for key in keys:
        validate_digest(key)


def project(row, blocks):
    """Select observations from a 57-call table, indexed by option."""
    table = row["table"]
    pairs = {(a, b): ((x, y), (u, v)) for a, b, x, y, u, v in table["pairs"]}
    logp, logits = [None]*10, [None]*10
    for b in blocks:
        if len(b) == 1:
            s = row["solo"][b[0]]
            logp[b[0]], logits[b[0]] = s["logp"], s["logits"]
        else:
            a, c = b
            (logp[a], logp[c]), (logits[a], logits[c]) = pairs[b]
    return dict(prefix=table["prefix"], cache=table["cache"], reference=table["reference"],
                logp=logp, logits=logits)


def scores(frame):
    return [Fraction(a) + Fraction(b) for a, b in zip(frame["reference"], frame["logp"])]


def leaders(values):
    top = max(values)
    return [i for i in LABELS if values[i] == top]


def result(frame, target):
    values = scores(frame)
    margin = values[target] - max(values[i] for i in LABELS if i != target)
    return dict(winners=leaders(values), lead=str(margin))


def compare(a, b):
    return dict(prefix=int(a["prefix"] != b["prefix"]), cache=int(a["cache"] != b["cache"]),
                reference=sum(x != y for x, y in zip(a["reference"], b["reference"])),
                logp=sum(x != y for x, y in zip(a["logp"], b["logp"])),
                logits=sum(x != y for x, y in zip(a["logits"], b["logits"])),
                winners=int(leaders(scores(a)) != leaders(scores(b))))


def summary(row, target):
    """Exact margins against *target*, including endpoints and all mixtures."""
    t = row["table"]
    _, minima = by_pairs(t["reference"], [s["logp"] for s in row["solo"]],
                         [e[:4] for e in t["pairs"]], target)
    result_by_layout = {k: result(project(row, b), target) for k, b in LAYOUTS.items()}
    return dict(**result_by_layout, adjacent=result(project(row, ADJACENT), target),
                leads=[str(m["lead"]) for m in minima])


def table_difference(live, old):
    """Compare one prefill, 90 paired and ten solo continuations. Winner is adjacent."""
    counts = compare(project(live, LAYOUTS["S"]), project(old, LAYOUTS["S"]))
    a, b = live["table"]["pairs"], old["table"]["pairs"]
    for key, columns in (("logp", (2, 3)), ("logits", (4, 5))):
        counts[key] += sum(x[j] != y[j] for x, y in zip(a, b) for j in columns)
    counts["winners"] = compare(project(live, ADJACENT), project(old, ADJACENT))["winners"]
    return counts


def validate_record(row, stamp, process):
    # Preserve both versions of the repeated edge. The original heldout
    # protocol rejects drift. Here each observation must independently pass
    # that validator, but the repeat is a control and never changes the table.
    table = row["table"]
    pairs = table["pairs"]
    require(len(pairs) == 45, "pair count")
    original, repeat = pairs[0], table["repeat"]
    for e in pairs + [repeat]:
        require(type(e) is list and len(e) == 6 and type(e[0]) is int and type(e[1]) is int,
                "edge record")
    changed = dump(original) != dump(repeat)
    if changed:
        h.validate(dict(row, table=dict(table, repeat=original)), stamp, process)
        h.validate(dict(row, table=dict(table, pairs=[repeat, *pairs[1:]])), stamp, process)
    else:
        h.validate(row, stamp, process)
    return changed


def inspect_item(lane, process, stamp, item, old, counts):
    index = stamp["index"]
    require(set(item) == {"live", "layouts", "calls"} and type(item["calls"]) is int
            and item["calls"] == 105, "item/calls")
    row = item["live"]
    changed = validate_record(row, stamp, process)
    target = leaders(scores(project(row, ADJACENT)))[0]
    old_target = leaders(scores(project(old, ADJACENT)))[0]
    drift = table_difference(row, old)
    counts["table_vs_history"].update(drift)
    layouts = []
    first = {}
    frames = item["layouts"]
    require(type(frames) is list and len(frames) == 6, "six layouts")
    for step, (name, frame) in enumerate(zip(ORDER[lane], frames)):
        validate_layout(frame, index, step, name)
        match = compare(frame, project(row, LAYOUTS[name]))
        prior = compare(frame, project(old, LAYOUTS[name]))
        counts["versus_table"].update(match)
        counts["versus_history"].update(prior)
        rec = dict(name=name, **result(frame, target), versus_table=match, versus_history=prior)
        if name in first:
            rec["repeat"] = compare(frame, first[name])
            counts["repeat"].update(rec["repeat"])
        else:
            first[name] = frame
        layouts.append(rec)
    return dict(index=index, target=target, historical_target=old_target,
                table=summary(row, target), history=summary(old, old_target),
                table_repeat_changed=changed, table_vs_history=drift, layouts=layouts)


def verify(lane, path):
    """Validate a complete lane. Uses the standard library and pinned local files only."""
    indices = order(lane)
    receipt = h.read(Path(path).read_bytes())
    require(set(receipt) == {"sha256", "data"}, "receipt fields")
    data = receipt["data"]
    require(receipt["sha256"] == h.digest(dump(data)), "receipt digest")
    process = data["process"]
    require(type(process) is str and re.fullmatch("[a-f0-9]{32}", process), "process ID")
    meta = {k: v for k, v in data.items() if k != "items"}
    require(dump(meta) == dump(header(lane, process)), "lane or inputs")
    plan, old = historical()
    require(process != plan["process"], "historical process")
    items = data["items"]
    require(type(items) is list and len(items) == len(indices), "complete lane required")
    counts = {key: Counter() for key in ("versus_table", "versus_history", "repeat",
                                         "table_vs_history")}
    reports = [inspect_item(lane, process, plan["tokens"][i-1], item, old[i], counts)
               for i, item in zip(indices, items)]
    return dict(lane=lane, process=process, calls=105*len(indices), items=reports,
                table_repeat_changes=sum(r["table_repeat_changed"] for r in reports),
                sha256=receipt["sha256"], **counts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="command", required=True)
    for mode in ("collect", "verify"):
        sub = modes.add_parser(mode)
        sub.add_argument("lane", type=int, choices=tuple(ORDER))
        if mode == "collect":
            sub.add_argument("model", type=Path)
            sub.add_argument("source", type=Path)
        sub.add_argument("path", type=Path)
    args = parser.parse_args()
    if args.command == "collect":
        collect(args.lane, args.model, args.source, args.path)
    else:
        print(dump(verify(args.lane, args.path)))


if __name__ == "__main__":
    main()
