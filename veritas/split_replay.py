"""Independently check every possible mix of pairs and singles on the primary rows."""
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
import json
from math import factorial

from .calibration_audit import require
from .pair_audit import read
from .solo_reachability import archive
from .split_guard import _item, _observe, SPLIT

N = 10
LABELS = tuple(range(N))


def involutions():
    """Assign the smallest unused label to itself or another unused label."""
    partner = [-1] * N

    def visit(free):
        if not free:
            yield tuple(partner)
            return
        i = free[0]
        for j in free:
            partner[i] = j
            partner[j] = i
            yield from visit(tuple(k for k in free[1:] if k != j))

    yield from visit(LABELS)


@lru_cache(maxsize=1)
def schedules():
    groups = [[] for _ in range(N // 2 + 1)]
    for v in involutions():
        if not all(v[v[i]] == i for i in LABELS):
            raise ArithmeticError(v)
        pairs = sum(i < j for i, j in enumerate(v))
        groups[pairs].append(v)
    for p, group in enumerate(groups):
        expected = factorial(N) // (factorial(N - 2*p) * 2**p * factorial(p))
        if len(group) != expected or len(set(group)) != expected:
            raise ArithmeticError((p, len(group), expected))
    return groups


@lru_cache(maxsize=N)
def lookups(target):
    # Store table positions in target-first order so exhaustive evaluation
    # compares the target to all nine opponents without a sort or a slice.
    order = (target,) + tuple(i for i in LABELS if i != target)
    return tuple(tuple(tuple(N*i + v[i] for i in order) for v in group)
                 for group in schedules())


def scores(row):
    """Return flat scores[i * 10 + j] for label i assigned to partner j."""
    table = row['table']
    ref = table['reference']
    cond = {}
    for solo in row['solo']:
        i = solo['choice']
        cond[i, i] = solo['logp']
    for i, j, x, y, *_ in table['pairs']:
        if not i < j:
            raise ValueError('orientation')
        cond[i, j], cond[j, i] = x, y
    if len(ref) != N or len(table['pairs']) != 45 or len(row['solo']) != N:
        raise ValueError('size')
    # Denominators of the loaded binary64 inputs are all powers of two.
    scale = max(x.as_integer_ratio()[1] for x in [*ref, *cond.values()])

    def units(x):
        num, den = x.as_integer_ratio()
        return num * (scale // den)

    base = list(map(units, ref))
    return [base[i] + units(cond[i, j]) for i in LABELS for j in LABELS], scale


def evaluate(values, scale):
    # Adjacent reference is the involution that toggles the last bit.
    target = max(LABELS, key=lambda i: values[N*i + (i ^ 1)])
    result = []
    for group in lookups(target):
        worst = None
        ties = losses = 0
        for t, a, b, c, d, e, f, g, h, i in group:
            rival = max(values[a], values[b], values[c], values[d], values[e],
                        values[f], values[g], values[h], values[i])
            lead = values[t] - rival
            if worst is None or lead < worst:
                worst = lead
            if lead < 0:
                losses += 1
            elif lead == 0:
                ties += 1
        result.append(dict(lead=str(Fraction(worst, scale)), losses=losses,
                           ties=ties, n=len(group)))
    return result


def check_witness(record, values, unit, t, p, exact):
    blocks = record["schedule"]
    require(all(len(b) in (1, 2) and tuple(sorted(b)) == b for b in blocks)
            and sum(len(b) == 2 for b in blocks) == p
            and sorted(v for b in blocks for v in b) == list(LABELS), "invalid partition")
    assigned = {v: values[N*v + b[~index]] for b in blocks for index, v in enumerate(b)}
    top = max(assigned[v] for v in LABELS if v != t)
    rival = record["rival"]
    require(rival != t and assigned[rival] == top, "rival does not attain lead")
    gap = Fraction(assigned[t] - top, unit)
    require(record["lead"] == gap == Fraction(exact["lead"]), "extremum disagrees")


def report(model):
    total = [0] * 6
    ties = [0] * 6
    hidden, positive, missed, shared = [], [], [], []
    better = endpoints = 0
    trace = sha256()
    adjacent = tuple((i, i+1) for i in range(0, 10, 2))
    for index, line in enumerate(archive(model), 1):
        item = read(line)
        require(item["table"]["meta"]["index"] == index, "primary order")
        grid, t, minima = _item(item)
        values, unit = scores(item)
        require(t == max(LABELS, key=lambda i: values[N*i + (i ^ 1)]), "reference")
        truth = evaluate(values, unit)
        for p, (record, exact) in enumerate(zip(minima, truth, strict=True)):
            check_witness(record, values, unit, t, p, exact)
            total[p] += exact["losses"] > 0
            ties[p] += exact["ties"]
        gaps = [m["lead"] for m in minima]
        endpoint = min(gaps[0], gaps[5])
        require(gaps[2] == gaps[3] == gaps[4] == min(gaps), "interior extremum")
        better += min(gaps) < endpoint
        endpoints += endpoint < 0
        if min(gaps) < 0 <= endpoint:
            hidden.append(index)
            if endpoint > 0:
                positive.append(index)
            if _observe(grid, t, SPLIT)["lead"] == min(gaps):
                shared.append(index)
            if all(_observe(grid, t, adjacent[:k] + ((a,), (b,)) + adjacent[k+1:])["lead"] >= 0
                   for k, (a, b) in enumerate(adjacent)):
                missed.append(index)
        entry = [index, t, truth, [m["schedule"] for m in minima]]
        trace.update(json.dumps(entry, separators=(",", ":")).encode() + b"\n")
    return dict(items=1000, schedule_counts=list(map(len, schedules())),
                strict_loss_items=total, tie_schedules=ties, endpoint_losses=endpoints,
                smaller_lead=better, missed_by_endpoints=hidden, both_positive=positive,
                missed_after_adjacent_splits=missed, shared_split_attains=shared,
                trace_sha256=trace.hexdigest())
