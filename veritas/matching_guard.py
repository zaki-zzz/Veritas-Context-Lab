"""Exact target margin in a complete even graph with one orientation per edge."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

from .pairing import _vector


def certify(reference, rows, candidate=None):
    """Find a worst matching for a single target in O(K²) score operations.

    Each row is [i,j,conditional_i,conditional_j] with i < j. A score is
    reference + conditional. The default target leads (0,1),(2,3),... .
    Every pair must be present once. No symmetry across row slots is assumed.
    """
    if not isinstance(reference, (tuple, list)) or not reference or len(reference) % 2:
        raise ValueError("a positive even number of candidates is required")
    k = len(reference)
    base = [Fraction(*x) for x in _vector(reference, k)]
    if not isinstance(rows, (tuple, list)) or len(rows) != k*(k-1)//2:
        raise ValueError("expected exactly K choose 2 rows")
    table = {}
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) != 4:
            raise ValueError("expected [i,j,score_i,score_j]")
        i, j, x, y = row
        if type(i) is not int or type(j) is not int or not 0 <= i < j < k or (i,j) in table:
            raise ValueError("invalid or duplicate edge")
        a, b = _vector((x, y), 2)
        table[i, j] = base[i] + Fraction(*a), base[j] + Fraction(*b)
    if candidate is None:
        candidate = max(range(k), key=lambda i: table[i-i%2, i-i%2+1][i%2])
    if type(candidate) is not int or not 0 <= candidate < k:
        raise ValueError("target outside graph")

    def best_disjoint(blocked):
        # Include both endpoints as potential rivals. Ties break deterministically.
        return max(((score, v, edge) for edge, pair in table.items()
                    if candidate not in edge and blocked not in edge
                    for v, score in zip(edge, pair)), default=None)

    best = best_disjoint(None)
    # Only the two endpoints of the best edge can block it.
    backups = {v: best_disjoint(v) for v in best[2]} if best else {}
    worst = None
    for partner in range(k):
        if partner == candidate:
            continue
        own = (min(candidate, partner), max(candidate, partner))
        mine, theirs = table[own] if candidate < partner else table[own][::-1]
        rival = (theirs, partner, own)
        outside = backups.get(partner, best)
        if outside is not None:
            rival = max(rival, outside)
        value, index, edge = rival
        choice = mine - value, index, own, edge
        if worst is None or choice < worst:
            worst = choice

    gap, rival, own, edge = worst
    forced = [own] if own == edge else [own, edge]
    used = {v for e in forced for v in e}
    free = iter(v for v in range(k) if v not in used)
    matching = tuple(forced + list(zip(free, free)))
    return dict(candidate=candidate, rival=rival, gap=gap, stable=gap > 0,
                matching=matching)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="JSON with reference and pairs")
    parser.add_argument("--candidate", type=int)
    args = parser.parse_args()
    try:
        data = json.loads(args.file.read_bytes())
        if not isinstance(data, dict):
            raise ValueError("expected object")
        result = certify(data.get("reference"), data.get("pairs"), args.candidate)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, default=str, indent=2))
    return 0 if result["stable"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
