"""Enumerate losses with integer arithmetic and vary the wheel, keeping scores fixed."""
from collections import Counter
from math import comb

from .calibration_audit import load, replay, require


def exact95(k, n):
    """Clopper-Pearson endpoints rounded outwards to one part per million."""
    if type(n) is not int or type(k) is not int or n < 1 or not 0 <= k <= n:
        raise ValueError("invalid binomial count")
    grid = 10**6
    total = grid**n

    def lower(events):
        if not events:
            return 0
        left, right = 0, grid
        # P(X >= events) = 1/40 at the exact lower endpoint.
        coefficients = [comb(n,i) for i in range(events)]
        while left+1 < right:
            p = (left+right)//2
            below = sum(c * p**i * (grid-p)**(n-i) for i,c in enumerate(coefficients))
            if 40*(total-below) <= total:
                left = p
            else:
                right = p
        return left

    return [lower(k), grid-lower(n-k)]


def audit_rotations(path):
    summary = replay(path)
    _, rows = load(path)
    return sensitivity(rows,summary)


def sensitivity(rows,summary):
    from proof_case import anchored_rotations, matchings, oracle, round_robin
    schedules = tuple(matchings(range(10)))
    losses = {m:0 for m in schedules}
    for index, row in enumerate(rows):
        ref = row["reference"]
        edges = [e[:4] for e in row["pairs"]]
        # Select the adjacent-pair winner again from exact integer scores.
        def remember(schedule, gap):
            if gap < 0:
                losses[schedule] |= 1 << index
        oracle(ref, edges, schedules, None, observe=remember)
    full = 0
    for mask in losses.values():
        full |= mask
    require(full.bit_count()==summary["strict_losses"], "disagree on number of losses")

    def misses(wheel):
        detected = 0
        for m in wheel:
            detected |= losses[m]
        return (full ^ detected).bit_count()

    fixed = misses(round_robin(list(range(10))))
    require(fixed==summary["missed_by_wheel"], "fixed wheel disagreement")
    variants = anchored_rotations()
    require(len(variants)==640, "rotation count")
    hist = Counter(map(misses,variants))
    return dict(summary, wheel_misses={str(k):v for k,v in sorted(hist.items())},
                loss_ci_ppm=exact95(full.bit_count(),len(rows)),
                miss_ci_ppm=exact95(fixed,len(rows)))
