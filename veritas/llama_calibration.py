"""Full-coverage calibration integration for the pinned 3B CPU scorer."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from time import perf_counter_ns
from uuid import uuid4

from . import calibration_audit as qwen
from . import llama_integration as llama
from . import smol_calibration as smol
from .calibration_audit import require, validate_one
from .cohort import digest
from .family_comparison import flags, overlap
from .heldout import save
from .pair_audit import read
from .pair_run import measure
from .words import dump

ROOT = llama.ROOT


def smoke():
    return read((ROOT / "llama-check.json").read_bytes())


def validate_plan(plan):
    require(type(plan) is dict and set(plan) == {
        "graph", "weights", "runtime", "process", "tokens", "split"}, "plan fields")
    require(plan["split"] == "calibration" and type(plan["tokens"]) is list and
            len(plan["tokens"]) == 200 and digest(dump(plan["tokens"])) == llama.CAL,
            "wrong input order or split")
    prior = smoke()
    require(type(plan["process"]) is str and re.fullmatch("[a-f0-9]{32}", plan["process"])
            and plan["process"] != prior["process"], "expected a fresh process")
    require(dump(plan["graph"]) == dump(read((ROOT / "llama-layout.json").read_bytes()))
            and plan["weights"] == llama.WEIGHTS
            and plan["runtime"] == ["1.32.0", "2.5.5"], "runtime or export")


def validate_records(plan, rows):
    validate_plan(plan)
    require(type(rows) is list and len(rows) == 200, "incomplete calibration")
    for stamp, row in zip(plan["tokens"], rows):
        try:
            validate_one(row, stamp, plan["process"])
        except (KeyError, IndexError, TypeError, AssertionError, OverflowError) as exc:
            raise ValueError("invalid calibration row") from exc


def memberships(left, middle, right, wheel):
    """Eight disjoint bins. Bits are Qwen, Smol, Llama in that order."""
    groups = left, middle, right
    ids = [[r["meta"]["qid"] for r in rows] for rows in groups]
    require(ids[0] and len(set(ids[0])) == len(ids[0]) and ids[0] == ids[1] == ids[2],
            "missing, repeated or misaligned IDs")
    tables = {metric: {f"{i:03b}": 0 for i in range(8)}
              for metric in ("strict_losses", "missed_by_wheel")}
    for trio in zip(*groups):
        values = [flags(row, wheel) for row in trio]
        for i, table in enumerate(tables.values()):
            table["".join(str(int(r[i])) for r in values)] += 1
    return tables


def projection(tables, expected, summary):
    codes = ("neither", "smol_only", "qwen_only", "both")
    for metric, table in tables.items():
        require(sum(table.values()) == summary["items"], "incomplete partition")
        for j, key in enumerate(codes):
            require(table[f"{j:02b}0"] + table[f"{j:02b}1"] == expected[metric][key],
                    "two-family projection changed")
        require(sum(n for mask, n in table.items() if mask[2] == "1") == summary[metric],
                "3B total changed")


def reference_rows():
    plan, left = qwen.load(ROOT / "calibration-int8.jsonl")
    qwen.validate_plan(plan)
    require(plan["env"]["name"] == "qwen" and len(left) == 200, "reference archive")
    for stamp, row in zip(plan["tokens"], left):
        validate_one(row, stamp, plan["process"])
    _, middle = smol.verified_rows(ROOT / "calibration-smol.jsonl")
    return left, middle


def compare(left, middle, rows, summary):
    from proof_case import round_robin

    wheel = round_robin(list(range(10)))
    tables = memberships(left, middle, rows, wheel)
    projection(tables, overlap(left, middle, wheel), summary)
    return tables


def endpoint_check():
    """Replay the two prior smoke records without claiming a full third sample."""
    prior = smoke()
    llama.verify(prior)
    indices = [s["index"] - 1 for s in llama.frozen_inputs()]
    selected = [[rows[i] for i in indices] for rows in reference_rows()]
    return compare(*selected, prior["records"], smol.summarize(prior["records"]))


def endpoint_drift(rows):
    results = []
    for stamp, old in zip(llama.frozen_inputs(), smoke()["records"]):
        new = rows[stamp["index"] - 1]
        require(old["meta"]["qid"] == new["meta"]["qid"] == stamp["qid"], "endpoint identity")
        results.append(dict(index=stamp["index"],
                            identical_reference=dump(old["reference"]) == dump(new["reference"]),
                            changed_pair_scores=sum(dump(a[:4]) != dump(b[:4])
                                                    for a, b in zip(old["pairs"], new["pairs"])),
                            changed_pair_logits=sum(a[4:] != b[4:]
                                                    for a, b in zip(old["pairs"], new["pairs"])),
                            identical_prefix=old["prefix"] == new["prefix"],
                            identical_cache=old["cache"] == new["cache"]))
    return results


def collect(source, root, output):
    require(not output.exists(), "a fresh output directory is required")
    graph, runtime, rows, decode = llama.prepare(root, source)
    process = uuid4().hex
    plan = dict(graph=graph, runtime=runtime, tokens=[s for s, _ in rows],
                split="calibration", process=process, weights=llama.WEIGHTS)
    validate_plan(plan)
    output.mkdir(parents=True)
    save(output / "plan.json", plan)
    for stamp, tokens in rows:
        if (output / "STOP").exists() or (output.parent / "STOP").exists():
            raise SystemExit("interrupted between items")
        start = perf_counter_ns()
        row = measure(decode, tokens, dict(**stamp, process=process))
        row["elapsed_ms"] = round((perf_counter_ns() - start) / 1e6)
        validate_one(row, stamp, process)
        index = stamp["index"]
        save(output / f"{index:04d}.json", row)
        if index == 1 or index % 10 == 0:
            print(f"Validated {index}/200 calibration items", flush=True)


def verified_rows(path):
    if path.is_dir():
        header = path / "plan.json"
        paths = [path / f"{i:04d}.json" for i in range(1, 201)]
        require(set(path.iterdir()) == set(paths) | {header}, "incomplete or extra files")
        plan = read(header.read_bytes())
        rows = [read(p.read_bytes()) for p in paths]
    else:
        first, *lines = path.read_bytes().splitlines()
        plan, rows = read(first), [read(line) for line in lines]
    validate_records(plan, rows)
    return plan, rows


def verify(path, source=None, export=None, report=None):
    plan, rows = verified_rows(path)
    raw = ("\n".join(map(dump, [plan, *rows])) + "\n").encode()
    labels = None
    if source is not None:
        from .calibration_labels import load_labels
        labels = load_labels(source)
    summary = smol.summarize(rows, labels)
    summary.update(sha256=sha256(raw).hexdigest(), endpoints=endpoint_drift(rows),
                   intersections=compare(*reference_rows(), rows, summary))
    for target, content in ((export, raw), (report, (dump(summary) + "\n").encode())):
        if target is not None:
            with target.open("xb") as stream:
                stream.write(content)
    return summary


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="command", required=True)
    run = modes.add_parser("collect")
    for option in ("root", "source", "output"):
        run.add_argument("--" + option, type=Path, required=True)
    check = modes.add_parser("verify")
    check.add_argument("path", type=Path)
    for option in ("source", "export", "report"):
        check.add_argument("--" + option, type=Path)
    args = vars(cli.parse_args())
    if args.pop("command") == "collect":
        collect(**args)
    else:
        print(json.dumps(verify(**args), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
