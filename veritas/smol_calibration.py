"""Second-family integration test using only the frozen calibration split."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from time import perf_counter_ns
from uuid import uuid4

from .calibration import MANIFEST_SHA, cohort, inputs
from .calibration_audit import outcome, require, validate_one
from .calibration_report import exact95
from .choice_coverage import analyze, check_counts
from .cohort import SOURCE, digest
from .heldout import save
from .pair_audit import read
from .pair_run import measure, setup
from .study import sha
from .words import dump, metadata

TOKENS = "5aeb52f54db6e75c558e29ed5b72a10dc82eeb0e6bc04f4e26b343484236811b"
EVAL_INPUTS = "db2f3d3b5a0244fc40a5986b17d6834220f89105450c10a4ba00a24195b0ba0b"
COMMITMENT = Path(__file__).resolve().parents[1] / "evidence" / "smol-inputs.json"


def verify_tokens(stamps, split):
    expected = TOKENS if split == "calibration" else EVAL_INPUTS
    require(split in ("calibration", "evaluation") and digest(dump(stamps)) == expected,
            "wrong token commitment")
    require([s["qid"] for s in stamps] == [q for q, _ in cohort(split)], "unexpected ID order")


def validate_plan(plan):
    require(isinstance(plan, dict) and set(plan) ==
            {"env", "manifest", "source", "split", "tokens", "process"}, "plan fields")
    require(dump(plan["env"]) == dump(metadata("smol")), "unexpected export")
    require(plan["split"] == "calibration" and plan["source"] == SOURCE
            and plan["manifest"] == MANIFEST_SHA, "calibration identity")
    job = plan["process"]
    require(type(job) is str and len(job) == 32 and all(c in "0123456789abcdef" for c in job),
            "invalid process")
    verify_tokens(plan["tokens"], "calibration")


def validate_records(plan, rows):
    validate_plan(plan)
    require(len(rows) == len(plan["tokens"]) == 200, "incomplete calibration")
    for stamp, row in zip(plan["tokens"], rows):
        try:
            validate_one(row, stamp, plan["process"])
        except (KeyError, IndexError, TypeError, AssertionError) as exc:
            raise ValueError("invalid calibration record") from exc


def input_summary(stamps):
    result = {}
    require(set(stamps) == {"calibration", "evaluation"}, "expected both input splits")
    for split, rows in stamps.items():
        verify_tokens(rows, split)
        sizes = [s["length"] for s in rows]
        result[split] = dict(items=len(rows), minimum=min(sizes), median=median(sizes),
                             maximum=max(sizes), sha256=digest(dump(rows)))
    return result


def preflight(source, root):
    from tokenizers import Tokenizer
    path = root / "tokenizer.json"
    require(sha(path) == metadata("smol")["tokenizer"], "unexpected tokenizer")
    tok = Tokenizer.from_file(str(path)).compile()
    stamps = {split: [s for s, _ in inputs(source, tok, split)]
              for split in ("calibration", "evaluation")}
    return input_summary(stamps)


def collect(source, root, output):
    require(not output.exists(), "a new output directory is required")
    env, _, tokenizer, engine = setup("smol", root)
    rows = inputs(source, tokenizer)
    process = uuid4().hex
    plan = dict(env=env, manifest=MANIFEST_SHA, source=SOURCE, split="calibration",
                process=process, tokens=[s for s, _ in rows])
    validate_plan(plan)
    output.mkdir(parents=True)
    save(output / "plan.json", plan)
    for stamp, tokens in rows:
        if (output / "STOP").exists() or (output.parent / "STOP").exists():
            raise SystemExit("interrupted between calibration items")
        start = perf_counter_ns()
        row = measure(engine, tokens, dict(**stamp, process=process))
        row["elapsed_ms"] = round((perf_counter_ns() - start) / 1e6)
        index = stamp["index"]
        save(output / f"{index:04d}.json", row)
        validate_one(row, stamp, process)
        if index == 1 or index % 10 == 0:
            print(f"Verified {index} of 200 calibration records", flush=True)


def verified_rows(path):
    if path.is_dir():
        files = [path / f"{i:04d}.json" for i in range(1, 201)]
        header = path / "plan.json"
        require(set(path.iterdir()) == set(files) | {header}, "missing or extra files")
        plan = read(header.read_bytes())
        rows = [read(f.read_bytes()) for f in files]
    else:
        header, *data = path.read_bytes().splitlines()
        plan = read(header)
        rows = [read(line) for line in data]
    validate_records(plan, rows)
    return plan, rows


def summarize(rows, labels=None):
    from proof_case import matchings, round_robin

    schedules = list(matchings(range(10)))
    wheel = round_robin(list(range(10)))
    margins = [outcome(r, schedules, wheel) for r in rows]
    coverage, keyed = analyze(rows, labels)
    strict = sum(m["worst"] < 0 for m in margins)
    misses = sum(m["missed"] for m in margins)
    results = dict(items=len(rows), calls=47 * len(rows), strict_losses=strict,
                   strict_loss_95_ppm=exact95(strict, len(rows)),
                   missed_by_wheel=misses, missed_by_wheel_95_ppm=exact95(misses, len(rows)),
                   initial_ties=sum(m["initial"] == 0 for m in margins),
                   worst_ties=sum(m["worst"] == 0 for m in margins), choices=coverage)
    if not coverage["top_tie_events"]:
        require(coverage["winner_change_items"] == strict
                and coverage["wheel_missed_winner_changes"] == misses, "inconsistent losses")
    if labels is not None:
        check_counts(keyed, coverage)
        results["correctness"] = keyed
    return results


def verify(path, source=None, export=None, report=None):
    plan, rows = verified_rows(path)
    raw = ("\n".join(map(dump, [plan, *rows])) + "\n").encode()
    labels = None
    if source is not None:
        from .calibration_labels import load_labels
        labels = load_labels(source)
    summary = dict(sha256=sha256(raw).hexdigest(), **summarize(rows, labels))
    if export is not None:
        with export.open("xb") as stream:
            stream.write(raw)
    if report is not None:
        with report.open("xb") as stream:
            stream.write((dump(summary) + "\n").encode())
    return summary


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(required=True, dest="command")
    for cmd in ("inputs", "collect"):
        parser = commands.add_parser(cmd)
        parser.add_argument("--source", type=Path, required=True)
        parser.add_argument("--root", type=Path, required=True)
        if cmd == "collect":
            parser.add_argument("--output", type=Path, required=True)
    parser = commands.add_parser("verify")
    parser.add_argument("path", type=Path)
    for flag in ("source", "export", "report"):
        parser.add_argument("--" + flag, type=Path)
    args = vars(cli.parse_args())
    command = args.pop("command")
    if command == "collect":
        collect(**args)
        return
    summary = preflight(**args) if command == "inputs" else verify(**args)
    print(json.dumps(summary, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
