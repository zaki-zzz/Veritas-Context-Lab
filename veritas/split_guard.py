"""Exact worst leads when a batch may be either a singleton or a pair."""
import argparse
from fractions import Fraction
import json

from .calibration_audit import require
from .pair_audit import read
from .pairing import _vector
from .solo_reachability import archive

# Shared explanatory witness, selected retrospectively on the two INT8 rows.
PAIRED = ((0, 9), (1, 2), (3, 4), (5, 6), (7, 8))
SPLIT = PAIRED[:2] + ((3,), (4,)) + PAIRED[3:]


def _totals(reference, solo, pairs):
    """Use self as partner for a singleton. Preserve both measured endpoints."""
    require(isinstance(reference, (tuple, list)), "reference vector")
    n = len(reference)
    require(n >= 2 and n % 2 == 0, "even number of labels required")
    ref = [Fraction(*x) for x in _vector(reference, n)]
    scores = {(i, i): ref[i] + Fraction(*x) for i, x in enumerate(_vector(solo, n))}
    require(isinstance(pairs, (tuple, list)) and len(pairs) == n*(n-1)//2, "pair count")
    for edge in pairs:
        require(isinstance(edge, (tuple, list)) and len(edge) == 4, "pair record")
        i, j, a, b = edge
        require(type(i) is int and type(j) is int and 0 <= i < j < n
                and (i, j) not in scores, "canonical pair required once")
        x, y = _vector((a, b), 2)
        scores[i, j] = ref[i] + Fraction(*x)
        scores[j, i] = ref[j] + Fraction(*y)
    return scores


def _minima(scores, n, t):
    """Each threat occupies at most two blocks. Keep the least lead per shape."""
    others = [v for v in range(n) if v != t]
    # One of the three lowest partners is compatible with any external pair.
    low = sorted(others, key=lambda k: (scores[t, k], k))[:3]
    best = {}

    def offer(rival, mate, opponent):
        # The two constrained blocks can be the same (a direct comparison).
        own = (t,) if mate == t else tuple(sorted((t, mate)))
        other = (rival,) if rival == opponent else tuple(sorted((rival, opponent)))
        forced = (own,) if own == other else (own, other)
        shape = (sum(len(b) == 2 for b in forced), sum(len(b) == 1 for b in forced))
        option = scores[t, mate] - scores[rival, opponent], rival, forced
        if shape not in best or option < best[shape]:
            best[shape] = option

    for i in others:
        offer(i, t, i)  # both single
        offer(i, i, t)  # together
        if n > 2:
            offer(i, next(v for v in low if v != i), i)
        for j in others:
            if j != i:
                offer(i, t, j)
                if n >= 4:
                    offer(i, next(v for v in low if v != i and v != j), j)

    result = []
    for p in range(n//2 + 1):
        gap, rival, blocks = min(entry for (pairs, solos), entry in best.items()
                                 if pairs <= p and solos <= n - 2*p)
        used = {v for b in blocks for v in b}
        rest = [i for i in range(n) if i not in used]
        upto = 2 * (p - sum(len(b) == 2 for b in blocks))
        fill = tuple(zip(rest[:upto:2], rest[1:upto:2])) + tuple((i,) for i in rest[upto:])
        result.append(dict(lead=gap, rival=rival, schedule=tuple(sorted(blocks + fill))))
    return result


def by_pairs(reference, solo, pairs, target=None):
    """One attaining partition per pair count, O(n²) comparisons and output size.

    Both solo and pair scores are conditional. Add reference terms exactly.
    Input [i,j,x,y] rows have i < j. The default target wins adjacent pairs.
    """
    scores = _totals(reference, solo, pairs)
    n = len(reference)
    if target is None:
        target = max(range(n), key=lambda i: scores[i, i ^ 1])
    require(type(target) is int and 0 <= target < n, "target index")
    return target, _minima(scores, n, target)


def _observe(scores, t, schedule):
    values = {i: scores[i, b[-1] if i == b[0] else b[0]] for b in schedule for i in b}
    rival = max(sorted(v for v in values if v != t), key=values.get)
    return dict(lead=values[t] - values[rival], rival=rival,
                target_score=values[t], rival_score=values[rival], schedule=schedule)


def _item(row):
    table = row["table"]
    require([b["choice"] for b in row["solo"]] == list(range(10)), "solo order")
    scores = _totals(table["reference"], [b["logp"] for b in row["solo"]],
                     [b[:4] for b in table["pairs"]])
    t = max(range(10), key=lambda i: scores[i, i ^ 1])
    return scores, t, _minima(scores, 10, t)


def one(model, index):
    require(1 <= index <= 1000, "item index must be in [1,1000]")
    scores, t, minima = _item(read(archive(model)[index-1]))

    def display(schedule):
        data = _observe(scores, t, schedule)
        return dict(blocks=" ".join("".join(chr(65+i) for i in b) for b in schedule),
                    rival=chr(65+data["rival"]), lead=str(data["lead"]),
                    lead_nat=float(data["lead"]), target_nat=float(data["target_score"]),
                    rival_nat=float(data["rival_score"]))

    return dict(model=model, item=index, target=chr(65+t),
                before=display(PAIRED), after=display(SPLIT),
                by_pair_count=[display(m["schedule"]) for m in minima])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--model", choices=("qwen", "fp"), default="qwen")
    cli.add_argument("--item", type=int, help="one-based index, otherwise replay the export")
    args = cli.parse_args()
    if args.item is None:
        from .split_replay import report
        output = report(args.model)
    else:
        output = one(args.model, args.item)
    print(json.dumps(output, indent=2))
