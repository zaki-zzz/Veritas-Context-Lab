"""Finite-pool reference for one nonnegative uint8 quantizer and one projection.

Exact rational arithmetic models nearest-even quantization with zero point 0.
There is no floating-point or multi-layer runtime guarantee here.
"""
from fractions import Fraction
import json
from .pairing import _vector


def _project(row, weights, maximum):
    scale = maximum / 255 if maximum else Fraction(1)
    return sum(w * round(v / scale) * scale for w, v in zip(weights, row))


def bounds(rows, weights, batch):
    """Tight per-row bounds across all size-batch subsets, without replacement."""
    if not isinstance(rows, (tuple, list)) or not rows or type(batch) is not int or not 1 <= batch <= len(rows):
        raise ValueError("invalid pool or batch")
    if not isinstance(weights, (tuple, list)) or not weights:
        raise ValueError("expected a projection")
    width = len(weights)
    def vector(xs):
        return [Fraction(*x) for x in _vector(xs, width)]
    w = vector(weights)
    xs = list(map(vector, rows))
    if any(min(row) < 0 for row in xs):
        raise ValueError("only nonnegative activations supported")
    peaks = list(map(max, xs))
    # A maximum M is attainable iff it covers the target, at least B rows
    # fit under it and the batch can include a row attaining M.
    cutoff = sorted(peaks)[batch - 1]
    attainable = sorted({m for m in peaks if m >= cutoff})
    result = []
    for row, peak in zip(xs, peaks):
        choices = [peak] if batch == 1 else (m for m in attainable if m >= peak)
        scores = [_project(row, w, m) for m in choices]
        result.append((min(scores), max(scores)))
    return result


def decision(intervals, candidate):
    """A sufficient all-schedules certificate. Overlap is inconclusive."""
    if type(candidate) is not int or not 0 <= candidate < len(intervals) or len(intervals) < 2:
        raise ValueError("expected a valid target and at least one rival")
    if any(lo > hi for lo, hi in intervals):
        raise ValueError("reversed bounds")
    return "certified" if all(intervals[candidate][0] > hi
                              for i, (_, hi) in enumerate(intervals) if i != candidate) else "unresolved"


def counterexample():
    pool = [[1, 1], [1.5, 0], [0, 1.75]]
    maxima = [max(hi for _, hi in bounds(pool, [1,1], b)) for b in (1,3)]
    return {"singleton_max": str(maxima[0]), "batch3_max": str(maxima[1]),
            "outside_singleton_range": maxima[1] > maxima[0]}


if __name__ == "__main__":
    print(json.dumps(counterexample()))
