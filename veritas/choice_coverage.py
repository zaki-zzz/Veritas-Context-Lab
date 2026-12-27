"""Audit all reachable choices for the two frozen calibration archives."""
import argparse
from collections import Counter
from fractions import Fraction
import json
from math import prod
from pathlib import Path

from .calibration_audit import load, require, validate_plan
from .calibration_report import exact95
from .heldout import LOCK, lock
from .loss_frequency import completions
from .matching_guard import certify
from .pair_audit import read

KEY_SUMMARY = LOCK.parent / "calibration-correctness.json"


def winner_counts(reference, pairs):
    """Count schedules won by each candidate. Smaller indices win exact ties.

    Each winning vertex has one incident edge in its matching. Its mate
    must lose, and every other edge must have both endpoints below the
    winner in the total order (exact sum, negative index).
    """
    if not isinstance(reference, (tuple, list)) or len(reference) > 16:
        raise ValueError("expected an even table of at most 16 candidates")
    proof = certify(reference, pairs)  # also validates the complete table
    n = len(reference)
    scores = {}
    for i, j, x, y in pairs:
        scores[i, j] = Fraction(reference[i]) + Fraction(x), -i
        scores[j, i] = Fraction(reference[j]) + Fraction(y), -j
    wins = [0] * n
    for (i, j), score in scores.items():
        if score > scores[j, i]:
            rest = tuple(v for v in range(n) if v != i and v != j)
            wins[i] += completions(scores, rest, score, True)
    total = prod(range(1, n, 2))
    require(sum(wins) == total, "winner counts do not partition the schedules")
    if proof["gap"] != 0:
        require((wins[proof["candidate"]] == total) == proof["stable"],
                "counts and margin disagree")
    return tuple(wins)


def sensitive(winners):
    """Which possible keys admit a correctness change relative to adjacent?"""
    return set(winners) if len(winners) > 1 else set()


def enumerate_choices(reference, pairs, schedules):
    """Independent oracle. Sum on a common integer lattice, then break ties."""
    parts = list(reference) + [v for e in pairs for v in e[2:]]
    unit = max(v.as_integer_ratio()[1] for v in parts)

    def scale(x):
        num, den = x.as_integer_ratio()
        return num * (unit // den)

    scores = {(a, b): (scale(reference[a]) + scale(u), scale(reference[b]) + scale(v))
              for a, b, u, v in pairs}
    results = []
    ties = 0
    for schedule in schedules:
        values = [None] * len(reference)
        for edge in schedule:
            i, j = edge
            values[i], values[j] = scores[edge]
        best = max(values)
        results.append(values.index(best))
        ties += values.count(best) > 1
    return results, ties


def summarize_choices(winners, adjacent, wheel):
    """Include the reference even when none of the nine rounds select it."""
    reachable = set(winners)
    sampled = {winners[adjacent]} | {winners[j] for j in wheel}
    keys = sensitive(reachable)
    missed = keys - sensitive(sampled)
    return dict(reachable=len(reachable), sampled=len(sampled),
                changeable_keys=len(keys), missed_keys=len(missed))


def transitions(out, totals, winners, adjacent, wheel, key):
    """Accumulate paired counts. Never write a key or per-item correctness."""
    start = winners[adjacent]
    right = start == key
    hits = winners.count(key)
    changed = any(w != start for w in winners)
    differs = 0 < hits < len(winners)
    detected = any((winners[j] == key) != right for j in wheel)
    out["initial_correct"] += right
    out["correct_to_wrong_items"] += right and changed
    out["wrong_to_correct_items"] += not right and hits > 0
    out["only_wrong_to_wrong_items"] += not right and changed and not hits
    out["correct_to_wrong_events"] += len(winners) - hits if right else 0
    out["wrong_to_correct_events"] += 0 if right else hits
    out["wrong_to_other_wrong_events"] += 0 if right else len(winners) - winners.count(start) - hits
    out["wheel_missed_key_change_items"] += differs and not detected
    for i, chosen in enumerate(winners):
        totals[i] += chosen == key


def analyze(rows, labels=None):
    from proof_case import matchings, round_robin

    schedules = list(matchings(range(10)))
    adjacent = schedules.index(tuple((i, i+1) for i in range(0, 10, 2)))
    wheel = [schedules.index(x) for x in round_robin(list(range(10)))]
    require(len(set(schedules)) == 945 and len(set(wheel)) == 9 and adjacent not in wheel,
            "unexpected schedule family")
    observed, summary = Counter(), Counter()
    totals = [0] * len(schedules)
    hist = Counter()
    for row in rows:
        ref = row["reference"]
        pairs = [e[:4] for e in row["pairs"]]
        wins = winner_counts(ref, pairs)
        chosen, ties = enumerate_choices(ref, pairs, schedules)
        hist_choices = Counter(chosen)
        require(wins == tuple(hist_choices[i] for i in range(10)), "choice count mismatch")
        coverage = summarize_choices(chosen, adjacent, wheel)
        hist[str(coverage["reachable"])] += 1
        # A second check evaluates all ten keys as binary decisions.
        direct = set()
        for key in range(10):
            right = chosen[adjacent] == key
            can_change = 0 < wins[key] < len(schedules)
            detected = any((chosen[j] == key) != right for j in wheel)
            if can_change and not detected:
                direct.add(key)
        sampled = {chosen[adjacent]} | {chosen[j] for j in wheel}
        require(direct == sensitive(set(chosen)) - sensitive(sampled)
                and len(direct) == coverage["missed_keys"], "key coverage mismatch")
        summary["possible_item_keys"] += coverage["changeable_keys"]
        summary["wheel_missed_item_keys"] += coverage["missed_keys"]
        summary["items_missing_a_winner"] += coverage["sampled"] < coverage["reachable"]
        summary["wheel_missed_winner_changes"] += coverage["sampled"] == 1 < coverage["reachable"]
        summary["winner_change_items"] += coverage["reachable"] > 1
        summary["winner_change_events"] += len(schedules) - wins[chosen[adjacent]]
        summary["top_tie_events"] += ties
        if labels is not None:
            transitions(observed, totals, chosen, adjacent, wheel, labels[row["meta"]["qid"]])
    if labels is not None:
        observed.update(same_schedule_min_correct=min(totals), same_schedule_max_correct=max(totals),
                        correct_events=sum(totals), top_tie_events=summary["top_tie_events"],
                        winner_change_items=summary["winner_change_items"])
    return dict(summary, distinct_winners=dict(sorted(hist.items()))), dict(observed)


def check_counts(counts, summary):
    """Check conservation laws offline. This cannot validate the answer key."""
    fields = {
        "same_schedule_min_correct", "same_schedule_max_correct", "initial_correct",
        "correct_to_wrong_items", "wrong_to_correct_items", "only_wrong_to_wrong_items",
        "correct_to_wrong_events", "wrong_to_correct_events", "wrong_to_other_wrong_events",
        "correct_events", "top_tie_events", "winner_change_items", "wheel_missed_key_change_items",
    }
    require(set(counts) == fields and all(type(v) is int and v >= 0 for v in counts.values()),
            "invalid aggregate fields")
    initial = counts["initial_correct"]
    lost, gained = counts["correct_to_wrong_items"], counts["wrong_to_correct_items"]
    wrong_only = counts["only_wrong_to_wrong_items"]
    loss_events, gains, other = (counts[n] for n in ("correct_to_wrong_events", "wrong_to_correct_events",
                                                     "wrong_to_other_wrong_events"))
    total = counts["correct_events"]
    low, high = counts["same_schedule_min_correct"], counts["same_schedule_max_correct"]
    require(lost <= initial and gained + wrong_only <= 200 - initial
            and lost + gained + wrong_only == counts["winner_change_items"] == summary["winner_change_items"]
            and counts["top_tie_events"] == summary["top_tie_events"]
            and counts["wheel_missed_key_change_items"] <= min(lost + gained, summary["items_missing_a_winner"])
            and lost <= loss_events <= 944 * lost and gained <= gains <= 944 * gained
            and wrong_only <= other and other + gains <= 944 * (gained + wrong_only)
            and loss_events + gains + other == summary["winner_change_events"]
            and total == initial * 945 - loss_events + gains
            and initial - lost <= low <= initial <= high <= initial + gained
            and 945 * low <= total <= 945 * high, "inconsistent correctness totals")


def _verify(source):
    frozen = lock()
    labels = None
    if source is not None:
        from .calibration_labels import load_labels
        labels = load_labels(source)
    stored = read(KEY_SUMMARY.read_bytes())
    require(set(stored) == {"int8", "fp32"}, "missing calibration comparison")
    coverage = {}
    for model, name in (("int8", "qwen"), ("fp32", "fp")):
        plan, rows = load(LOCK.parent / f"calibration-{model}.jsonl")
        validate_plan(plan)
        require(plan["env"] == frozen["calibration"][name]["env"] and len(rows) == 200
                and [r["meta"]["qid"] for r in rows] == [t["qid"] for t in plan["tokens"]],
                "unexpected calibration rows")
        summary, measured = analyze(rows, labels)
        check_counts(stored[model], summary)
        if source is not None:
            require(measured == stored[model], "source-backed correctness mismatch")
        summary["missing_winner_95_ppm"] = exact95(summary["items_missing_a_winner"], len(rows))
        coverage[model] = summary
    return coverage, stored


def replay():
    coverage, _ = _verify(None)
    return coverage


def correctness_report(table):
    """Two descriptive question-level intervals per export, in parts per million."""
    results = {}
    for model, c in table.items():
        changes = c["correct_to_wrong_items"] + c["wrong_to_correct_items"]
        missed = c["wheel_missed_key_change_items"]
        results[model] = dict(c, correctness_change_95_ppm=exact95(changes, 200),
                              missed_correctness_change_95_ppm=exact95(missed, 200))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="pinned local MMLU-Pro Parquet file")
    args = parser.parse_args()
    try:
        result, checked = _verify(args.source)
    except OSError:
        parser.error("cannot open the calibration inputs")
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, sort_keys=True, indent=2))
    if args.source is None:
        print("Offline coverage and arithmetic verified. Use --source to check correctness.")
    else:
        print(json.dumps(correctness_report(checked), sort_keys=True, indent=2))
        print("Source-backed calibration counts verified.")


if __name__ == "__main__":
    main()
