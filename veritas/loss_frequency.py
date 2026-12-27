"""Count strict losses of one target over uniformly weighted perfect matchings."""
from collections import Counter
from fractions import Fraction
from functools import lru_cache
import json
from math import prod
from pathlib import Path

from .matching_guard import certify


def completions(scores, rest, limit, strict):
    """Count perfect matchings on the induced graph of admissible edges."""
    def allowed(a, b):
        high = max(scores[a, b], scores[b, a])
        return high < limit if strict else high <= limit

    @lru_cache(None)
    def visit(nodes):
        if not nodes:
            return 1
        return sum(visit(nodes[1:i] + nodes[i+1:])
                   for i, b in enumerate(nodes[1:], 1) if allowed(nodes[0], b))

    total = visit(rest)
    visit.cache_clear()
    return total


def frequency(reference, pairs, candidate=None):
    """Use the same validated input and leader as matching_guard.certify.

    Small tables only. This exact count is exponential in the candidate
    count, unlike the quadratic test for the existence of a strict loss.
    """
    if len(reference) > 16:
        raise ValueError("exact frequency is limited to 16 candidates")
    proof = certify(reference, pairs, candidate)
    target = proof["candidate"]
    scores = {}
    for a, b, u, v in pairs:
        scores[a, b] = Fraction(reference[a]) + Fraction(u)
        scores[b, a] = Fraction(reference[b]) + Fraction(v)
    nodes = range(len(reference))
    total = prod(range(1, len(reference), 2))
    safe = wins = 0
    for partner in nodes:
        if partner == target:
            continue
        threshold = scores[target, partner]
        rival = scores[partner, target]
        rest = tuple(i for i in nodes if i != target and i != partner)
        if rival <= threshold:
            safe += completions(scores, rest, threshold, False)
        if rival < threshold:
            wins += completions(scores, rest, threshold, True)
    losses = total - safe
    if (losses > 0) != (proof["gap"] < 0) or (wins == total) != proof["stable"]:
        raise ValueError("frequency disagrees with the worst margin")
    return dict(candidate=target, total=total, losses=losses, ties=safe-wins, wins=wins)


def calibration(path, *, details=False):
    from proof_case import matchings, oracle, round_robin
    from .calibration_audit import load
    _, rows = load(path)
    schedules = list(matchings(range(10)))
    wheel = set(round_robin(list(range(10))))
    results = []
    for row in rows:
        pairs = [edge[:4] for edge in row["pairs"]]
        result = frequency(row["reference"], pairs)
        events = Counter()

        def record(schedule, gap):
            if gap < 0:
                events["losses"] += 1
                events["fixed"] += int(schedule in wheel)
            elif gap == 0:
                events["ties"] += 1

        oracle(row["reference"], pairs, schedules, None, observe=record)
        if (len(schedules) != result["total"] or events["losses"] != result["losses"]
                or events["ties"] != result["ties"]):
            raise ValueError("frequency disagrees with exhaustive integer count")
        results.append(dict(result, index=row["meta"]["index"], fixed=events["fixed"]))

    cases = [r for r in results if r["losses"]]
    missed = [r["losses"] for r in cases if not r["fixed"]]
    # This comparison uses independent draws, not nine distinct schedules.
    expected = sum((Fraction(r["total"] - r["losses"], r["total"])**9
                    for r in cases), Fraction(0))
    out = dict(items=len(rows), vulnerable=len(cases), missed=len(missed),
               schedules_per_item=len(schedules), ties=sum(r["ties"] for r in results),
               losses=sum(r["losses"] for r in cases), losses_on_missed=sum(missed),
               missed_histogram={str(k): v for k, v in sorted(Counter(missed).items())},
               fixed_events=sum(r["fixed"] for r in cases),
               expected_misses_nine_draws=str(expected))
    if details:
        out["rows"] = results
    return out


if __name__ == "__main__":
    print(json.dumps({name: calibration(Path(f"evidence/calibration-{name}.jsonl"), details=True)
                      for name in ("int8", "fp32")}, indent=2))
