"""Measure fixed adjacent pairs across four separate sessions on one host."""
import argparse
from collections import Counter
from fractions import Fraction
from math import exp, fsum
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from uuid import uuid4

from . import int8_control
from .calibration import inputs, MANIFEST_SHA
from .calibration_audit import require, validate_one, validate_plan
from .cancel_audit import digest, probabilities
from .cohort import SOURCE
from .cpu_repeat import FLAGS, cpu
from .orientation import check_plan
from .pair_audit import read
from .words import dump

PLAN = ("default", "1", "1", "default")
PAIRS = [(i, i + 1) for i in range(0, 10, 2)]
CONTRASTS = ((0, 1), (3, 2), (0, 3), (1, 2))
SCHEMA = "adjacent-precision/1"


def validate(row, stamp, job):
    require(set(row) == {"meta", "reference", "cache", "prefix", "before", "after",
                         "pairs", "repeat", "elapsed_ms"}, "record fields")
    require(dump(row["meta"]) == dump(dict(**stamp, process=job)), "item or process")
    require(type(row["elapsed_ms"]) is int and row["elapsed_ms"] > 0, "elapsed time")
    for key in ("cache", "prefix", "before"):
        digest(row[key])
    require(row["before"] == row["after"], "cache changed")
    ref = row["reference"]
    probabilities(ref, 10)
    require(fsum(map(exp, ref)) <= 1 + 1e-12, "label mass")
    order = PAIRS if stamp["index"] % 2 else PAIRS[::-1]
    pairs = row["pairs"]
    require(type(pairs) is list and len(pairs) == 5, "five adjacent calls")
    seen = {}
    for edge, key in zip(pairs, order, strict=True):
        require(type(edge) is list and len(edge) == 6 and dump(edge[:2]) == dump(key),
                "adjacent order")
        probabilities(edge[2:4], 2)
        for sha, val in zip(edge[4:], edge[2:4]):
            digest(sha)
            require(seen.setdefault(sha, val) == val, "same output, different scores")
    require(dump(row["repeat"]) == dump(pairs[0]), "repeat changed")


def worker(root, source, slot):
    from .pair_run import decode_pairs, setup
    precision = PLAN[slot]
    env, _, tok, decode = setup("qwen", root, precision=precision == "1")
    rows = inputs(source, tok)
    process = uuid4().hex
    plan = dict(env=env, source=SOURCE, manifest=MANIFEST_SHA, process=process,
                split="calibration", tokens=[stamp for stamp, _ in rows])
    validate_plan(plan)
    records = []
    for stamp, tokens in rows:
        start = perf_counter_ns()
        prefix = tokens["prompt"] + tokens["common"]
        row = decode_pairs(decode, tokens, dict(**stamp, process=process),
                           decode(prefix, save=True), adjacent=True)
        row["elapsed_ms"] = round((perf_counter_ns() - start) / 1e6)
        validate(row, stamp, process)
        records.append(row)
        if len(records) % 25 == 0:
            print("Process", slot, "validated", len(records), flush=True)
    return dict(plan=plan, precision=precision, probe=int8_control.probe(precision),
                records=records)


def collect(root, source, lane, parent):
    runs, info = [], cpu()
    with TemporaryDirectory(dir=parent) as temp:
        for slot in range(len(PLAN)):
            path = Path(temp) / f"{slot}.json"
            subprocess.run([sys.executable, "-B", "-m", "veritas.adjacent_precision", "worker",
                            "--root", str(root), "--source", str(source), "--slot",
                            str(slot), "--output", str(path)], check=True)
            runs.append(read(path.read_bytes()))
            require(cpu() == info, "CPU metadata changed")
    return dict(schema=SCHEMA, lane=lane, cpu=info, runs=runs)


def endpoint(row):
    letters = row["reference"]
    pairs = sorted(e for e in row["pairs"] if tuple(e[:2]) in PAIRS)
    newline = [v for e in pairs for v in e[2:4]]
    outputs = [v for e in pairs for v in e[4:6]]
    totals = [Fraction(a) + Fraction(b) for a, b in zip(letters, newline, strict=True)]
    top = max(totals)
    return dict(prefix=row["prefix"], cache=row["cache"], letters=letters,
                newline=newline, outputs=outputs, top=[i for i, v in enumerate(totals) if v == top])


def contrast(a, b):
    counts = Counter()
    for x, y in zip(a, b, strict=True):
        for key in ("prefix", "cache", "letters", "newline", "outputs", "top"):
            counts[key] += x[key] != y[key]
        counts["scores"] += x["letters"] != y["letters"] or x["newline"] != y["newline"]
    return dict(counts)


def history():
    results = []
    for name in ("calibration-int8", "ordered-qwen"):
        header, *rows = Path(f"evidence/{name}.jsonl").read_bytes().splitlines()
        plan = read(header)
        if name == "ordered-qwen":
            check_plan(plan, "qwen")
        else:
            validate_plan(plan)
            require(plan["env"]["name"] == "qwen", "need INT8")
        values = []
        for stamp, line in zip(plan["tokens"], rows, strict=True):
            record = read(line)
            row = record["forward"] if name == "ordered-qwen" else record
            validate_one(row, stamp, plan["process"])
            values.append(endpoint(row))
        results.append(values)
    return results


def compare(tables):
    contrasts = {f"{a}:{b}": contrast(tables[a], tables[b]) for a, b in CONTRASTS}
    stable_switch = sum(a["top"] == d["top"] != b["top"] == c["top"]
                        for a, b, c, d in zip(*tables, strict=True))
    ties = [sum(len(x["top"]) > 1 for x in table) for table in tables]
    return dict(contrasts=contrasts, stable_switch=stable_switch, ties=ties)


def verify(receipt, previous):
    require(set(receipt) == {"schema", "cpu", "lane", "runs"} and receipt["schema"] == SCHEMA
            and dump(receipt["lane"]) in ("1", "2"), "receipt header")
    info = receipt["cpu"]
    require(set(info) == {"model", "flags"} and type(info["model"]) is str and
            0 < len(info["model"]) <= 180 and info["model"].isprintable() and
            info["flags"] == sorted(FLAGS.intersection(info["flags"])), "CPU metadata")
    controls, tables, seen = [], [], set()
    for run, precision in zip(receipt["runs"], PLAN, strict=True):
        require(set(run) == {"plan", "probe", "records", "precision"} and
                run["precision"] == precision and
                int8_control.validate(run["probe"])["precision"] == precision, "setting")
        controls.append({k: run["probe"][k]["errors"] for k in ("safe", "extreme")})
        plan = run["plan"]
        validate_plan(plan)
        job = plan["process"]
        require(plan["env"]["name"] == "qwen" and job not in seen, "model or duplicate process")
        seen.add(job)
        table = []
        for stamp, row in zip(plan["tokens"], run["records"], strict=True):
            validate(row, stamp, job)
            table.append(endpoint(row))
        tables.append(table)
    return dict(lane=receipt["lane"], cpu=info, calls=sum(map(len, tables)) * 7,
                controls=controls, **compare(tables),
                calibration=[contrast(t, previous[0]) for t in tables],
                ordered=[contrast(t, previous[1]) for t in tables])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode", required=True)
    for mode in ("collect", "worker"):
        parser = modes.add_parser(mode)
        for arg in ("source", "root", "output"):
            parser.add_argument("--" + arg, type=Path, required=True)
        if mode == "collect":
            parser.add_argument("--lane", type=int, choices=(1, 2), required=True)
        else:
            parser.add_argument("--slot", type=int, choices=range(4), required=True)
    modes.add_parser("verify").add_argument("path", type=Path)
    args = cli.parse_args()
    if args.mode == "verify":
        print(dump(verify(read(args.path.read_bytes()), history())))
        return
    require(not args.output.exists(), "need fresh output")
    if args.mode == "worker":
        data = worker(args.root, args.source, args.slot)
    else:
        data = collect(args.root, args.source, args.lane, args.output.parent)
        verify(data, history())
    with args.output.open("xb") as f:
        f.write((dump(data) + "\n").encode())


if __name__ == "__main__":
    main()
