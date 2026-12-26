"""Exact ten-option pair audit. python -m veritas.pairing file.json [--all]."""
import argparse
from collections import Counter
from functools import lru_cache
from itertools import combinations, permutations
import json
from math import isfinite
from pathlib import Path

OPTIONS = tuple(range(10))
EDGES = tuple(combinations(OPTIONS, 2))


def _match(free):
    if not free:
        yield ()
        return
    for k in range(1, len(free)):
        for tail in _match(free[1:k] + free[k+1:]):
            yield ((free[0], free[k]),) + tail


@lru_cache(None)
def schedules(fixed=True):
    """Visit each feasible schedule once in lexicographic order."""
    if fixed:
        return tuple(tuple(zip(range(5), right)) for right in permutations(range(5, 10)))
    return tuple(_match(OPTIONS))


def _vector(values, size):
    if not isinstance(values, (list, tuple)) or len(values) != size:
        raise ValueError(f"expected {size} scores")
    if any(type(x) not in (float, int) or type(x) is float and not isfinite(x)
           for x in values):
        raise ValueError("scores must be finite numbers")
    return [x.as_integer_ratio() for x in values]


def _scores(reference, pairs):
    if (not isinstance(pairs, dict) or set(pairs) != set(EDGES)
            or any(type(k) is not int for key in pairs for k in key)):
        raise ValueError("need all 45 unique pairs i < j")
    ref = _vector(reference, 10)
    parts = {e: _vector(pairs[e], 2) for e in EDGES}
    # Binary64 denominators are powers of two. Use one integer lattice so
    # both addition and the comparison with exactly 1/1,000,000 stay exact.
    scale = max(d for group in [ref, *parts.values()] for _, d in group)

    def units(x):
        n, d = x
        return n * (scale // d)

    values = {e: tuple(units(ref[i]) + units(v) for i, v in zip(e, parts[e]))
              for e in EDGES}
    return values, scale


def _swap_stats(winners):
    """Each unordered single exchange among 120 assignments is counted once."""
    order = schedules()
    ids = {s: i for i, s in enumerate(order)}
    changes = 0
    witness = None
    for k, edges in enumerate(order):
        for i, j in combinations(range(5), 2):
            if edges[i][1] > edges[j][1]:
                continue
            swap = list(edges)
            swap[i], swap[j] = (i, edges[j][1]), (j, edges[i][1])
            other = ids[tuple(swap)]
            if winners[k] != winners[other]:
                changes += 1
                if witness is None:
                    witness = (k, other)
    return changes, witness


def analyze(reference, pairs, correct, fixed=True):
    """Compare feasible joint rankings, including ties and nonwinning pairs."""
    if type(correct) is not int or correct not in OPTIONS:
        raise ValueError("correct must be an integer in 0..9")
    values, scale = _scores(reference, pairs)
    order = schedules(fixed)
    first = None
    varying = False
    winners = []
    low = [None] * len(EDGES)
    high = low.copy()
    for edges in order:
        scores = [0] * 10
        for i, j in edges:
            scores[i], scores[j] = values[i, j]
        if first is None:
            first = scores
        varying |= scores != first
        top = max(scores)
        winners.append(tuple(i for i, s in enumerate(scores) if s == top))
        for k, (i, j) in enumerate(EDGES):
            delta = scores[i] - scores[j]
            if low[k] is None or delta < low[k]:
                low[k] = delta
            if high[k] is None or delta > high[k]:
                high[k] = delta
    counts = Counter(winners)
    reversals = [(i, j) for (i, j), a, b in zip(EDGES, low, high) if a < 0 < b]
    robust = any(-a * 1_000_000 > scale and b * 1_000_000 > scale
                 for a, b in zip(low, high))
    result = dict(changed=len(counts) > 1, varying=varying, counts=dict(counts),
                  correct_changed=len({correct in w for w in counts}) > 1,
                  tie=any(len(w) > 1 for w in counts), reversal=bool(reversals),
                  reversed_pairs=reversals, robust=robust, winners=winners)
    if fixed:
        result["swaps"], result["witness"] = _swap_stats(winners)
    return result


def parse_pairs(table):
    """Accept compact four-column scores or six-column instrument records."""
    if not isinstance(table, list):
        raise ValueError("expected an array of pair rows")
    pairs = {}
    for row in table:
        if not isinstance(row, list) or len(row) not in (4, 6):
            raise ValueError("expected [i, j, score_i, score_j] with optional hashes")
        i, j = row[:2]
        if type(i) is not int or type(j) is not int or (i, j) in pairs:
            raise ValueError("invalid or duplicate edge")
        pairs[i, j] = row[2:4]
    return pairs


def report(row, fixed=True):
    """Compact JSON report including a directly replayable witness."""
    if not isinstance(row, dict) or not {"reference", "pairs", "correct"} <= row.keys():
        raise ValueError("need reference, pairs and correct")
    answer = analyze(row["reference"], parse_pairs(row["pairs"]), row["correct"], fixed)
    winners = answer.pop("winners")
    answer["counts"] = [{"top": k, "n": n} for k, n in answer["counts"].items()]
    if answer.get("witness"):
        answer["witness"] = [dict(edges=schedules()[k], top=winners[k])
                             for k in answer["witness"]]
    return answer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="one ten-option JSON score matrix")
    parser.add_argument("--all", action="store_true", help="allow row changes (945 schedules)")
    parser.add_argument("--fail-on-change", action="store_true",
                        help="exit 1 if the maximizing set varies")
    args = parser.parse_args()
    try:
        data = json.loads(args.file.read_text(encoding="utf8"))
        result = report(data, fixed=not args.all)
    except (ValueError, OSError) as e:
        parser.error(str(e))
    print(json.dumps(result, indent=2))
    if args.fail_on_change and result["changed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
