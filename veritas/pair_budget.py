"""Smallest disruption of the adjacent pairing that can change a decision."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json

from .calibration_audit import require
from .pair_audit import read
from .pairing import OPTIONS
from .row_exchanges import _table
from .solo_reachability import archive

BUDGETS = (0, 2, 3, 4)


def _cost(i, j):
    return set() if (i ^ 1) == j else {i // 2, j // 2}


def _force(n, edges):
    """Install disjoint required edges by switching only their current pairs."""
    mate = [i ^ 1 for i in range(n)]
    for i, j in edges:
        a, b = mate[i], mate[j]
        if a != j:
            mate[i], mate[j], mate[a], mate[b] = j, i, b, a
    return tuple((i, j) for i, j in enumerate(mate) if i < j)


def _scores_on(pairs, table):
    scores = [None] * (2 * len(pairs))
    for i, j in pairs:
        scores[i], scores[j] = table[i, j]
    return scores


def _frontier(table, n):
    """Return exact integer margins and attaining schedules by replacement budget."""
    start = tuple((i, i + 1) for i in range(0, n, 2))
    initial = _scores_on(start, table)
    t = initial.index(max(initial))
    own = {j: table[t, j][0] if t < j else table[j, t][1] for j in range(n) if j != t}
    lowest = sorted(own, key=own.get)[:3]
    best = {}

    for (x, y), scores in table.items():
        if t in (x, y):
            partners = (y if x == t else x,)
            rival = scores[1] if x == t else scores[0]
        else:
            # Reusing a reference pair or touching an already broken pair
            # can save cost. Otherwise take the cheapest score avoiding x,y.
            partners = {t ^ 1, x ^ 1, y ^ 1, *lowest} - {t, x, y}
            rival = max(scores)
        broken = _cost(x, y)
        for j in partners:
            cost = len(broken | _cost(t, j))
            option = (own[j] - rival, cost, j, x, y)
            if cost not in best or option < best[cost]:
                best[cost] = option

    frontier = []
    for budget in BUDGETS:
        gap, cost, j, x, y = min(v for c, v in best.items() if c <= budget)
        forced = ((t, j),) if t in (x, y) else ((t, j), (x, y))
        pairs = _force(n, forced)
        scores = _scores_on(pairs, table)
        r = max((k for k in range(n) if k != t), key=scores.__getitem__)
        require(cost == len(set(start) - set(pairs)), "replacement count")
        require(scores[t] - scores[r] == gap, "witness margin")
        frontier.append((gap, cost, pairs, r))
    return t, frontier


def analyze(reference, pairs):
    """Audit one ten-label score table. Each (i,j,x,y) uses i < j."""
    from proof_case import round_robin

    table, unit = _table(reference, pairs)
    t, frontier = _frontier(table, len(OPTIONS))
    loss = next((cost for gap, cost, _, _ in frontier if gap < 0), None)
    missed = loss is not None
    if missed:
        for layout in round_robin(list(OPTIONS)):
            scores = _scores_on(layout, table)
            if scores[t] < max(scores):
                missed = False
                break
    return dict(target=t, wheel_miss=missed, first_loss=loss, worst_cost=frontier[-1][1],
                witnesses=[dict(budget=b, changed=cost, pairs=m, rival=r,
                                margin=str(Fraction(gap, unit)))
                           for b, (gap, cost, m, r) in zip(BUDGETS, frontier)])


def rows(model, item=None):
    require(model in ("qwen", "fp"), "unsupported primary archive")
    require(item is None or type(item) is int and 1 <= item <= 1000, "item outside 1..1000")
    for i, line in enumerate(archive(model), 1):
        if item is not None and item != i:
            continue
        table = read(line)["table"]
        require(table["meta"]["index"] == i, "item order")
        result = analyze(table["reference"], [e[:4] for e in table["pairs"]])
        yield dict(model=model, item=i, **result)


def summary(model):
    first, worst, missed = Counter(), Counter(), Counter()
    digest = sha256()
    for row in rows(model):
        first[str(row["first_loss"] or "none")] += 1
        worst[str(row["worst_cost"])] += 1
        if row["wheel_miss"]:
            missed[str(row["first_loss"])] += 1
        digest.update((json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n").encode())
    return dict(first_loss=dict(first), worst_cost=dict(worst),
                first_loss_on_misses=dict(missed), sha256=digest.hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=("qwen", "fp"), default="qwen")
    parser.add_argument("--item", type=int, choices=range(1, 1001), metavar="1..1000")
    parser.add_argument("--json", action="store_true", help="include exact witness margins and pairs")
    args = parser.parse_args()
    if args.item is None:
        print(json.dumps(summary(args.model), indent=2, sort_keys=True))
        return
    row = next(rows(args.model, args.item))
    if args.json:
        print(json.dumps(row, indent=2))
        return
    labels = "ABCDEFGHIJ"
    print(f"{args.model} #{args.item}   target {labels[row['target']]}   "
          f"first loss {row['first_loss']}   worst cost {row['worst_cost']}")
    print("Budget  Changed  Pairs           Rival  Lead (nat)")
    for w in row["witnesses"]:
        m = " ".join(labels[i] + labels[j] for i, j in w["pairs"])
        print(f"{w['budget']:6}  {w['changed']:7}  {m}  {labels[w['rival']]:>5}  "
              f"{float(Fraction(w['margin'])):+.7f}")


if __name__ == "__main__":
    main()
