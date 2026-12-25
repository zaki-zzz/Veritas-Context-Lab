"""Audit a study without modifying its run. Publish only a complete local export."""
import argparse
from collections import Counter, defaultdict
import csv
import io
import json
import math
from pathlib import Path
import statistics

from .records import validate, require
from .study import WEIGHTS, SCHEDULE_SEED, schedule, summarize, label, atomic, write_json, sha
from .study_report import render

OUTCOMES = ("hit", "miss", "full_count_with_limit", "truncated", "input_shortfall",
            "output_limit", "unverified", "http_400")


def load_study(folder, partial=False):
    protocol = json.loads((folder / "protocol.json").read_text(encoding="utf8"))
    models = protocol["models"]
    expected_models = (list(WEIGHTS)[:2], list(WEIGHTS)[2:])
    require(list(models) in expected_models and all(models[m] == WEIGHTS[m] for m in models),
            "unexpected model identities")
    plan = list(schedule(list(models)))
    require(protocol["seed"] == SCHEDULE_SEED and
            protocol["schedule"] == json.loads(json.dumps(plan)), "unexpected schedule")
    require(protocol["cpu_only"] is True and protocol["max_output"] == 32
            and protocol["threads"] == 5, "unexpected settings")
    order = [(idx, *block, *pair) for idx, (block, grid) in enumerate(plan) for pair in grid]
    path = folder / "records.jsonl"
    raw = path.read_bytes() if path.exists() else b""
    if raw and not raw.endswith(b"\n"):
        require(partial, "unfinished record")
        raw = raw[:raw.rfind(b"\n") + 1]
    records = [json.loads(line) for line in raw.splitlines()]
    require(len(records) <= len(order), "excess rows")
    require(partial or len(records) == len(order), "not all cases have been run")
    baseline = {}
    for row, slot in zip(records, order):
        validate(row)
        keys = ("block", "model", "capacity", "seed", "length", "position")
        require(tuple(row[k] for k in keys) == slot, "unexpected case order or identity")
        require(row["label"] == label(*slot[1:3]) and row["source"] == "llama.cpp"
                and row["trial"] == 1 and row["max_output"] == 32, "mislabeled record")
        require(row["prompt_sha256"] and summarize(row) in OUTCOMES, "non-study error")
        require(all(isinstance(row[k], (int, float)) and math.isfinite(row[k]) and row[k] > 0
                    for k in ("wall_s", "rss_mib")), "invalid hardware timing")
        pair = (row["capacity"], row["case"])
        inputs = (row["expected"], row["prompt_sha256"], row["needle_start"], row["needle_tokens"])
        require(baseline.setdefault(pair, inputs) == inputs, "unequal paired prompts")
    return protocol, records, len(order)


def median(rows, key):
    vals = [r[key] for r in rows if r[key] is not None]
    return round(statistics.median(vals), 3) if vals else None


def stats(rows):
    counts = Counter(summarize(r) for r in rows)
    eligible = counts["hit"] + counts["miss"]
    return dict(n=len(rows), **{k: counts[k] for k in OUTCOMES}, eligible=eligible,
                hit_rate=round(counts["hit"] / eligible, 4) if eligible else None,
                ttft_n=sum(r["ttft_ms"] is not None for r in rows),
                median_ttft_ms=median(rows, "ttft_ms"),
                median_decode_tokens_per_s=median(rows, "decode_tokens_per_s"),
                median_rss_mib=median(rows, "rss_mib"))


def table(rows, keys):
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[k] for k in keys)].append(row)
    output = io.StringIO()
    writer = csv.DictWriter(output, [*keys, *stats([])], lineterminator="\n")
    writer.writeheader()
    for cell, group in sorted(groups.items()):
        writer.writerow({**dict(zip(keys, cell)), **stats(group)})
    return output.getvalue()


def differences(rows):
    groups = defaultdict(dict)
    for row in rows:
        groups[(row["capacity"], row["case"])][row["model"]] = row
    result = []
    for (cap, case), pair in sorted(groups.items()):
        if len(pair) != 2:
            continue
        a, b = (pair[k] for k in list(WEIGHTS)[:2])
        eligible = all(row["outcome"] in ("hit", "miss") for row in (a, b))
        d = None
        if eligible and a["ttft_ms"] is not None and b["ttft_ms"] is not None:
            d = round(b["ttft_ms"] - a["ttft_ms"], 3)
        result.append(dict(capacity=cap, case=case, q4=summarize(a), q8=summarize(b),
                           both_scored=eligible, scored_ttft_q8_minus_q4_ms=d))
    return result


def export(folder, dest):
    protocol, rows, total = load_study(folder)
    dest.mkdir(parents=True, exist_ok=False)
    # Protocol and selected measurements only. No raw server output or model answers.
    safe_protocol = {k: protocol[k] for k in ("schedule", "models", "seed", "max_output",
                                             "threads", "cpu_only", "server_sha256")}
    write_json(dest / "protocol.json", safe_protocol)
    measurements = ("block", "model", "capacity", "case", "position", "length", "seed",
                    "prompt_sha256", "needle_start", "needle_tokens", "truncated",
                    "evaluated_tokens", "prompt_n", "output_limited", "output_tokens",
                    "exact", "ttft_ms", "ttft_basis", "elapsed_ms", "decode_tokens_per_s",
                    "tokens_per_s", "rss_mib", "wall_s", "retries")
    lines = [json.dumps({**{k: row[k] for k in measurements}, "classification": summarize(row)})
             for row in rows]
    atomic(dest / "observations.jsonl", "\n".join(lines) + "\n")
    atomic(dest / "by-length.csv", table(rows, ["model", "capacity", "length"]))
    atomic(dest / "by-position.csv", table(rows, ["model", "capacity", "length", "position"]))
    if pairs := differences(rows):
        write_json(dest / "pairs.json", pairs)
    progress = dict(status="complete", completed=total, total=total, updated="Final snapshot")
    atomic(dest / "report.html", render(progress, rows))
    write_json(dest / "checksums.json", {f.name: sha(f) for f in sorted(dest.iterdir())})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--export", type=Path, help="new output directory for a complete run")
    args = parser.parse_args()
    if args.export:
        export(args.folder, args.export)
    _, rows, total = load_study(args.folder, partial=not args.export)
    print(json.dumps(dict(recorded=len(rows), planned=total, paired=len(differences(rows)),
                          outcomes=Counter(summarize(r) for r in rows)), indent=2))


if __name__ == "__main__":
    main()
