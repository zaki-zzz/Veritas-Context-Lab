"""Exhaustive integer check of the best attainable lead for a fixed target."""
from fractions import Fraction
from functools import lru_cache
from math import lcm


@lru_cache(maxsize=5)
def _schedules(n):
    from proof_case import matchings, round_robin

    if n not in (2, 4, 6, 8, 10):
        raise ValueError("expected an even size from 2 through 10")
    adjacent = tuple((i, i + 1) for i in range(0, n, 2))
    sample = {adjacent}
    wheel = list(range(n))
    if n == 10:
        sample.update(round_robin(wheel))
    elif n > 2:
        # The archived wheel is specialized to ten vertices. Use its same
        # fixed pivot and opposite ends for the smaller synthetic tables.
        for _ in range(n - 1):
            edges = zip(wheel[:n // 2], reversed(wheel))
            sample.add(tuple(sorted((min(a, b), max(a, b)) for a, b in edges)))
            wheel.insert(1, wheel.pop())
    return tuple((m, m == adjacent, m in sample) for m in matchings(range(n)))


def enumerate_target(reference, pairs, target):
    """Enumerate the complete validated table without rounding any score sums."""
    n = len(reference)
    schedules = _schedules(n)
    ratios = [v.as_integer_ratio() for v in reference]
    ratios.extend(v.as_integer_ratio() for _, _, x, y in pairs for v in (x, y))
    unit = lcm(*(d for _, d in ratios))
    terms = [num * (unit // den) for num, den in ratios]
    edges = {}
    for k, (a, b, _, _) in enumerate(pairs):
        p = n + 2*k
        edges[a, b] = terms[a] + terms[p], terms[b] + terms[p + 1]

    others = [i for i in range(n) if i != target]
    scores = [0] * n
    winners = set()
    wins = 0
    best = None
    adjacent = sampled = False
    for matching, initial, observed in schedules:
        for i, j in matching:
            scores[i], scores[j] = edges[i, j]
        # Inside a matching, max keeps the first (lowest-index) tied rival.
        rival = max(others, key=scores.__getitem__)
        gap = scores[target] - scores[rival]
        # Between matchings the higher rival index breaks equal-margin ties.
        if best is None or (gap, rival) > best:
            best = gap, rival
        if gap > 0 or (gap == 0 and target < rival):
            winners.add(target)
            wins += 1
            adjacent |= initial
            sampled |= observed
        else:
            winners.add(rival)
    return dict(gap=Fraction(best[0], unit), rival=best[1], wins=wins,
                total=len(schedules), adjacent=adjacent, sampled=sampled,
                unanimous=len(winners) == 1)
