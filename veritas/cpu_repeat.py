"""Cross two fixed Llama inputs with process, order and x64 precision."""
import argparse
from hashlib import sha256
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from uuid import uuid4

from . import int8_control, llama_integration as llama
from .calibration_audit import require, validate_one
from .llama_calibration import smoke, verified_rows
from .llama_replay import ARCHIVE, _endpoints
from .pair_audit import read
from .words import dump

PLAN = (("default", "SLSL"), ("1", "SLSL"), ("1", "LS"), ("default", "LS"),
        ("default", "LS"), ("1", "LS"), ("1", "SL"), ("default", "SL"))
FLAGS = frozenset("avx avx2 avx_vnni avx512f avx512bw avx512_vnni avx512vnni amx_int8 fma".split())
HEADER = ("graph", "weights", "runtime", "process")


def cpu():
    fields = {}
    path = Path("/proc/cpuinfo")
    if sys.platform == "linux" and path.exists():
        for line in path.read_text().split("\n\n")[0].splitlines():
            key, _, value = line.partition(":")
            fields[key.strip()] = value.strip()
    return dict(model=fields.get("model name", platform.machine() or "unknown"),
                flags=sorted(FLAGS.intersection(fields.get("flags", "").split())))


def worker(root, source, slot):
    from .pair_run import measure
    precision, order = PLAN[slot]
    graph, runtime, rows, decode = llama.prepare(root, source, x64_precision=precision == "1")
    job = uuid4().hex
    stamps = dict(zip("SL", llama.frozen_inputs(), strict=True))
    records = []
    for letter in order:
        stamp = stamps[letter]
        actual, tokens = rows[stamp["index"] - 1]
        require(actual == stamp, "unexpected model input")
        start = perf_counter_ns()
        row = measure(decode, tokens, dict(**stamp, process=job))
        row["elapsed_ms"] = round((perf_counter_ns() - start) / 1e6)
        validate_one(row, stamp, job)
        records.append(row)
    return dict(graph=graph, weights=llama.WEIGHTS, runtime=runtime, process=job,
                slot=slot, precision=precision, order=order, records=records,
                probe=int8_control.probe(precision))


def collect(root, source, lane, parent):
    runs = []
    info = cpu()
    with TemporaryDirectory(dir=parent) as temp:
        for slot in range(len(PLAN)):
            path = Path(temp) / f"{slot}.json"
            print("Starting slot", slot, *PLAN[slot], flush=True)
            subprocess.run([sys.executable, "-B", "-m", "veritas.cpu_repeat", "worker",
                            "--root", str(root), "--source", str(source), "--slot",
                            str(slot), "--output", str(path)], check=True)
            runs.append(read(path.read_bytes()))
    require(cpu() == info, "CPU metadata changed")
    return dict(version=1, lane=lane, cpu=info, runs=runs)


def validate(receipt, seen):
    require(set(receipt) == {"version", "lane", "cpu", "runs"} and
            dump(receipt["version"]) == "1" and dump(receipt["lane"]) in ("1", "2"),
            "repeat header")
    info = receipt["cpu"]
    require(set(info) == {"model", "flags"} and type(info["model"]) is str and
            0 < len(info["model"]) <= 180 and info["model"].isprintable() and
            info["flags"] == sorted(FLAGS.intersection(info["flags"])), "CPU description")
    stamps = dict(zip("SL", llama.frozen_inputs(), strict=True))
    runs = receipt["runs"]
    require(type(runs) is list and len(runs) == len(PLAN), "incomplete jobs")
    for slot, (run, (precision, order)) in enumerate(zip(runs, PLAN, strict=True)):
        require(set(run) == {*HEADER, "slot", "precision", "order", "records", "probe"}
                and type(run["slot"]) is int and run["slot"] == slot and
                (run["precision"], run["order"]) == (precision, order), "process schedule")
        require(int8_control.validate(run["probe"])["precision"] == precision, "control setting")
        job = run["process"]
        require(job not in seen, "repeated process")
        seen.add(job)
        rows = run["records"]
        require(type(rows) is list and len(rows) == len(order), "incomplete process")
        for letter, row in zip(order, rows, strict=True):
            validate_one(row, stamps[letter], job)
        for i in range(0, len(order), 2):
            block = rows[i:i+2]
            header = {key: run[key] for key in HEADER}
            llama.verify(dict(header, records=block if order[i] == "S" else block[::-1]))


def endpoint(row):
    summary, winners, terms = _endpoints(row)
    scores = [row["reference"], sorted(edge[:4] for edge in row["pairs"])]
    summary.update(index=row["meta"]["index"],
                   sha256=sha256(dump(scores).encode()).hexdigest())
    return summary, winners, terms, row


def change(left, right):
    a, first, x, old = left
    b, second, y, new = right
    require(a["index"] == b["index"] and old["meta"]["input"] == new["meta"]["input"],
            "compared different inputs")
    return dict(index=a["index"], scores_changed=a["sha256"] != b["sha256"],
                prefix_changed=old["prefix"] != new["prefix"], cache_changed=old["cache"] != new["cache"],
                adjacent_changed=a["winner"] != b["winner"],
                changed_reference=sum(i != j for i, j in zip(old["reference"], new["reference"], strict=True)),
                changed_conditionals=sum(x[k] != y[k] for k in x),
                changed_winners=sum(i != j for i, j in zip(first, second, strict=True)))


def history():
    initial = smoke()
    llama.verify(initial)
    plan, rows = verified_rows(ARCHIVE)
    require(plan["process"] != initial["process"], "same archive process")
    pairs = [(endpoint(old), endpoint(rows[old["meta"]["index"]-1])) for old in initial["records"]]
    return [dict(smoke=a[0], calibration=b[0], delta=change(a, b)) for a, b in pairs]


def contrasts(left, right=None):
    """Pair occurrences by item. All process slots are zero based."""
    def compare(i, k, j, m):
        return dict(slots=[i, k, j, m], **change(left[i][k], other[j][m]))

    other = left if right is None else right
    if right is not None:
        return [compare(i, k, i, k) for i, run in enumerate(left) for k in range(len(run))]
    return dict(
        within=[compare(i, k, i, k+2) for i in (0, 1) for k in range(2)],
        process=[compare(i, k, 7-i, k) for i in range(4) for k in range(2)],
        order=[compare(i, k, j, 1-k) for i, j in ((0, 3), (7, 4), (1, 2), (6, 5)) for k in range(2)],
        precision=[compare(i, k, j, k) for i, j in ((0, 1), (3, 2), (4, 5), (7, 6))
                   for k in range(len(left[i]))])


def verify(*receipts):
    require(len(receipts) in (1, 2), "supply one or both jobs")
    lanes, tables, seen = {}, [], set()
    for receipt in sorted(receipts, key=lambda x: x["lane"]):
        validate(receipt, seen)
        key = str(receipt["lane"])
        require(key not in lanes, "duplicate lane")
        runs = receipt["runs"]
        table = [[endpoint(row) for row in run["records"]] for run in runs]
        tables.append(table)
        lanes[key] = dict(cpu=receipt["cpu"], contrasts=contrasts(table),
                          controls=[{s: run["probe"][s]["errors"] for s in ("safe", "extreme")}
                                    for run in runs],
                          outcomes=[[row[0] for row in run] for run in table])
    return dict(lanes=lanes, between=contrasts(*tables) if len(tables) == 2 else None)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode", required=True)
    modes.add_parser("verify").add_argument("receipts", nargs="+", type=Path)
    modes.add_parser("history")
    for mode in ("collect", "worker"):
        parser = modes.add_parser(mode)
        for field in ("root", "source", "output"):
            parser.add_argument("--" + field, type=Path, required=True)
        if mode == "collect":
            parser.add_argument("--lane", type=int, choices=(1, 2), required=True)
        else:
            parser.add_argument("--slot", type=int, choices=range(len(PLAN)), required=True)
    args = cli.parse_args()
    if args.mode == "history":
        print(dump(history()))
    elif args.mode == "verify":
        print(dump(verify(*(read(path.read_bytes()) for path in args.receipts))))
    else:
        require(not args.output.exists(), "expected fresh output path")
        if args.mode == "collect":
            result = collect(args.root, args.source, args.lane, args.output.parent)
            verify(result)
        else:
            result = worker(args.root, args.source, args.slot)
        with args.output.open("xb") as stream:
            stream.write((dump(result) + "\n").encode())


if __name__ == "__main__":
    main()
