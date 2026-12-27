"""Offline replay of the 200-item 3B calibration run and its two shared inputs."""
import argparse
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path

from . import llama_calibration as run
from .calibration_audit import require
from .choice_coverage import check_counts
from .pair_audit import read
from .row_exchanges import EVENTS, _table, analyze, layout
from .words import dump

ARCHIVE = run.ROOT / "calibration-llama.jsonl"
REPORT = run.ROOT / "llama-summary.json"


def _endpoints(record):
    ref = record["reference"]
    pairs = [edge[:4] for edge in record["pairs"]]
    scores, unit = _table(ref, pairs)
    terms = {(i, j): x for i, j, x, _ in pairs}
    terms.update({(j, i): y for i, j, _, y in pairs})
    grid, _, _, _, adjacent = layout()
    rows = []
    for matching in grid:
        values = [None] * 10
        for i, j in matching:
            values[i], values[j] = scores[i, j]
        rows.append(values)
    winners = [row.index(max(row)) for row in rows]
    t = winners[adjacent]
    worst = min(row[t] - max(row[:t] + row[t+1:]) for row in rows)
    result = dict(winner=t, worst=str(Fraction(worst, unit)),
                  top_ties=sum(row.count(max(row)) > 1 for row in rows))
    return result, winners, terms


def compare_rows(old, new):
    """Align already validated records by input stamp, then by directed endpoint."""
    try:
        original, current = old["meta"], new["meta"]
        require(all(dump(original[k]) == dump(current[k]) for k in ("index", "qid", "length", "input"))
                and original["process"] != current["process"], "different input or reused process")
        before, wins, left = _endpoints(old)
        after, rerun, right = _endpoints(new)
        return dict(index=original["index"], old=before, new=after,
                    changed_winners=sum(a != b for a, b in zip(wins, rerun, strict=True)),
                    changed_reference=sum(a != b for a, b in zip(old["reference"], new["reference"], strict=True)),
                    changed_conditionals=sum(left[k] != right[k] for k in left))
    except (KeyError, IndexError, TypeError, OverflowError) as exc:
        raise ValueError("malformed comparison records") from exc


def check_summary(stored, actual, keyed):
    """Only the source-backed path checks the answer-dependent fields directly."""
    try:
        check_counts(stored["correctness"], stored["choices"])
        expected = dict(stored)
        if not keyed:
            del expected["correctness"]
        require(dump(actual) == dump(expected), "3B calibration summary mismatch")
    except (KeyError, TypeError) as exc:
        raise ValueError("incomplete 3B summary") from exc


def row_control(rows):
    ids = {event: [] for event in EVENTS}
    for n, row in enumerate(rows, 1):
        require(row["meta"]["index"] == n, "calibration order")
        flags = analyze(row["reference"], [p[:4] for p in row["pairs"]])
        for key in EVENTS:
            if flags[key]:
                ids[key].append(n)
    missed = set(ids["fixed_miss"])
    return dict(counts={k: len(v) for k, v in ids.items()},
                among_misses={k: len(missed.intersection(v)) for k, v in ids.items()},
                item_lists_sha256=sha256(dump(ids).encode()).hexdigest())


def replay(source=None):
    stored = read(REPORT.read_bytes())
    measured = run.verify(ARCHIVE, source=source)
    check_summary(stored, measured, source is not None)
    _, rows = run.verified_rows(ARCHIVE)
    endpoints = [compare_rows(old, rows[old["meta"]["index"]-1])
                 for old in run.smoke()["records"]]
    models = ("qwen", "smol", "llama")
    contrasts = {name: row_control(data)
                 for name, data in zip(models, (*run.reference_rows(), rows), strict=True)}
    for metric, event in (("strict_losses", "loss"), ("missed_by_wheel", "fixed_miss")):
        cells = measured["intersections"][metric]
        for i, name in enumerate(models):
            require(contrasts[name]["counts"][event] == sum(v for mask, v in cells.items() if mask[i] == "1"),
                    "row audit and three-way table disagree")
    return dict(calibration=measured, answer_key_checked=source is not None,
                row_control=contrasts, two_run_comparison=endpoints)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="optional pinned MMLU-Pro Parquet to verify correctness")
    print(json.dumps(replay(parser.parse_args().source), indent=2))
