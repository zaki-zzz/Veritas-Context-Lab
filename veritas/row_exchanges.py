"""Post hoc, label-free comparison of schedules at identical batch positions."""
import argparse
from collections import defaultdict
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from itertools import combinations
import json

from .calibration_audit import require
from .pair_audit import read
from .pairing import OPTIONS, _scores, schedules
from .solo_reachability import archive

EVENTS = ("loss", "fixed_miss", "within", "exchange", "ae_first", "top_tie",
          "leader_fixed", "adjacent_fixed", "challenger_fixed", "both_kinds")
FIRST = tuple(range(5))


@lru_cache(maxsize=1)
def layout():
    """Group existing matchings by their row-zero labels and list undirected swaps."""
    from proof_case import round_robin

    grid = schedules(fixed=False)
    index = {m: k for k, m in enumerate(grid)}
    groups = defaultdict(list)
    swaps = []
    for k, pairs in enumerate(grid):
        groups[tuple(i for i, _ in pairs)].append(k)
        for a, b in combinations(FIRST, 2):
            i, j = pairs[a]
            u, v = pairs[b]
            # i < u < v, so i can take v. Require u < j and count only
            # the direction in which the two right endpoints start sorted.
            if u < j < v:
                other = list(pairs)
                other[a], other[b] = (i, v), (u, j)
                moved = (1 << i) | (1 << j) | (1 << u) | (1 << v)
                swaps.append((k, index[tuple(other)], moved))

    fixed = tuple(index[m] for m in round_robin(list(OPTIONS)))
    adjacent = index[tuple((i, i + 1) for i in OPTIONS[::2])]
    require((len(index), len(groups), len(swaps), len(groups[FIRST])) ==
            (945, 42, 3150, 120), "schedule coverage")
    return grid, dict(groups), tuple(swaps), fixed, adjacent


def _table(reference, pairs):
    require(isinstance(pairs, (list, tuple)) and len(pairs) == 45, "expected 45 pairs")
    edges = {}
    for edge in pairs:
        require(isinstance(edge, (list, tuple)) and len(edge) == 4, "invalid pair")
        i, j, x, y = edge
        require(type(i) is int and type(j) is int and 0 <= i < j < 10 and (i, j) not in edges,
                "expected unique pairs with smaller index first")
        edges[i, j] = x, y
    return _scores(reference, edges)


def _partner(m, t):
    return next(i if j == t else j for i, j in m if t in (i, j))


def _describe(m, target, edges, unit):
    scores = [None] * 10
    for i, j in m:
        scores[i], scores[j] = edges[i, j]
    rival = max((i for i in OPTIONS if i != target), key=scores.__getitem__)
    gap = Fraction(scores[target] - scores[rival], unit)
    return dict(pairs=m, winners=[i for i in OPTIONS if scores[i] == max(scores)],
                lead=str(gap),
                scores=[str(Fraction(value, unit)) for value in scores])


def _analyze(reference, pairs, hits=None):
    grid, groups, swaps, fixed, adjacent = layout()
    edges, unit = _table(reference, pairs)
    initial = [value for edge in grid[adjacent] for value in edges[edge]]
    target = initial.index(max(initial))
    rivals = tuple(i for i in OPTIONS if i != target)
    gaps, winners = [], []
    scores = [None] * 10
    for m in grid:
        for i, j in m:
            scores[i], scores[j] = edges[i, j]
        best = max(scores)
        winners.append(scores.index(best) if scores.count(best) == 1 else None)
        gaps.append(scores[target] - max(scores[i] for i in rivals))

    loss = min(gaps) < 0
    examples = {}
    if loss:
        for key, members in groups.items():
            win = next((k for k in members if gaps[k] > 0), None)
            lose = next((k for k in members if gaps[k] < 0), None)
            if win is not None and lose is not None:
                examples.setdefault("within", (win, lose))
                if key == FIRST:
                    examples["ae_first"] = (win, lose)

        for number, (a, b, moved) in enumerate(swaps):
            if gaps[a] < 0 < gaps[b]:
                a, b = b, a
            elif not gaps[b] < 0 < gaps[a]:
                continue
            if hits is not None:
                hits[number] += 1
            examples.setdefault("exchange", (a, b))
            if not moved & (1 << target):
                examples.setdefault("leader_fixed", (a, b))
                if _partner(grid[a], target) == (target ^ 1):
                    examples.setdefault("adjacent_fixed", (a, b))
            if winners[b] is not None and not moved & (1 << winners[b]):
                examples.setdefault("challenger_fixed", (a, b))

    result = dict(leader=target, loss=loss, fixed_miss=loss and all(gaps[k] >= 0 for k in fixed),
                  top_tie=None in winners, within="within" in examples, exchange="exchange" in examples,
                  ae_first="ae_first" in examples, leader_fixed="leader_fixed" in examples,
                  adjacent_fixed="adjacent_fixed" in examples,
                  challenger_fixed="challenger_fixed" in examples,
                  both_kinds="leader_fixed" in examples and "challenger_fixed" in examples)
    if not result["top_tie"]:
        require(result["within"] == result["exchange"], "lost a strict exchange on a tie-free path")

    def describe(k):
        return _describe(grid[k], target, edges, unit)

    result["witnesses"] = {kind: dict(win=describe(a), loss=describe(b))
                           for kind, (a, b) in examples.items()}
    result["adjacent"] = describe(adjacent)
    return result


def analyze(reference, pairs):
    """Return strict-reversal flags and complete witnesses for one ten-option table."""
    return _analyze(reference, pairs)


def _row(line, index, hits=None):
    table = read(line)["table"]
    require(table["meta"]["index"] == index, "item order")
    return _analyze(table["reference"], [edge[:4] for edge in table["pairs"]], hits)


def one(model, index):
    require(type(index) is int and 1 <= index <= 1000, "expected index from 1 to 1000")
    return dict(model=model, item=index, **_row(archive(model)[index - 1], index))


def replay_model(model, *, details=False):
    hits = [0] * len(layout()[2])
    items = {name: [] for name in EVENTS}
    trace = sha256()
    for i, raw in enumerate(archive(model), 1):
        result = _row(raw, i, hits)
        for event in EVENTS:
            if result[event]:
                items[event].append(i)
        trace.update((json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n").encode())
    missed = set(items["fixed_miss"])
    report = dict(counts={k: len(v) for k, v in items.items()},
                  among_misses={k: len(missed.intersection(v)) for k, v in items.items()},
                  no_row_reversal=sorted(set(items["loss"]) - set(items["within"])),
                  fixed_exchange_range=[min(hits), max(hits)], witness_sha256=trace.hexdigest())
    if details:
        report["items"] = items
    return report


def replay():
    grid, groups, swaps, _, _ = layout()
    return dict(schedules=len(grid), classes=len(groups), exchanges=len(swaps),
                within_pairs=sum(len(g)*(len(g)-1)//2 for g in groups.values()),
                qwen=replay_model("qwen"), fp=replay_model("fp"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=("qwen", "fp"), default="qwen")
    parser.add_argument("--item", type=int, help="one-based item, default to all 1,000")
    args = parser.parse_args()
    output = one(args.model, args.item) if args.item is not None else replay_model(args.model, details=True)
    print(json.dumps(output, indent=2))
