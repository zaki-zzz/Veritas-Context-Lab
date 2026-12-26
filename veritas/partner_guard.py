"""Find the worst feasible margin of one candidate in a complete two-slot grid."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

from .pairing import _vector


def certify(reference, rows, candidate=None):
    """Return the exact minimum lead and a schedule attaining it in O(n²) work.

    A complete n by n grid is required. Scores must depend only on the pair.
    Candidate i in [0,n) always occupies the first slot. The remaining n
    candidates always occupy the second. Choose a diagonal winner by default.
    """
    if not isinstance(reference, (list, tuple)) or not reference or len(reference) % 2:
        raise ValueError("expected 2n reference scores")
    n = len(reference) // 2
    ref = [Fraction(*x) for x in _vector(reference, 2*n)]
    if not isinstance(rows, (list, tuple)) or len(rows) != n*n:
        raise ValueError("expected a complete n by n grid")
    scores = {}
    baseline = [None] * (2*n)
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) != 4:
            raise ValueError("expected [i, j, first, second]")
        i, j = row[:2]
        if (type(i) is not int or type(j) is not int or not 0 <= i < n <= j < 2*n
                or (i, j) in scores):
            raise ValueError("invalid or duplicate cross-slot pair")
        a, b = _vector(row[2:], 2)
        scores[i, j] = ref[i] + Fraction(*a), ref[j] + Fraction(*b)
        if j == n + i:
            baseline[i], baseline[j] = scores[i, j]
    if candidate is None:
        candidate = baseline.index(max(baseline))
    if type(candidate) is not int or not 0 <= candidate < 2*n:
        raise ValueError("candidate index outside the grid")

    # Orient the grid so the chosen candidate lies on the row axis. For each
    # column retain the strongest rival outside the chosen row. Only the best
    # two columns can be needed when the candidate consumes one column.
    right = candidate >= n
    own = {}
    other = {}
    for edge, pair in scores.items():
        i, j = edge[::-1] if right else edge
        x, y = pair[::-1] if right else pair
        if i == candidate:
            own[j] = (x, y, edge)
        else:
            rival = (x, i, edge) if x >= y else (y, j, edge)
            if j not in other or rival > other[j]:
                other[j] = rival
    best = sorted(other, key=other.get, reverse=True)[:2]
    worst = None
    for partner, (value, opposing, own_edge) in own.items():
        # The rival can be the partner itself or either endpoint of any
        # disjoint edge. Both choices extend to a complete matching.
        rivals = [(opposing, partner, own_edge)]
        rivals.extend(other[j] for j in best if j != partner)
        score, rival, edge = max(rivals)
        option = value - score, rival, own_edge, edge
        if worst is None or option < worst:
            worst = option
    gap, rival, own_edge, edge = worst
    forced = dict((own_edge, edge))
    used = set(forced.values())
    free = iter(j for j in range(n, 2*n) if j not in used)
    partners = tuple(forced[i] if i in forced else next(free) for i in range(n))
    return dict(candidate=candidate, gap=gap, stable=gap > 0, partners=partners, rival=rival)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="JSON with reference and n² pairs")
    parser.add_argument("--candidate", type=int, help="zero-based index (default: diagonal leader)")
    args = parser.parse_args()
    try:
        data = json.loads(args.file.read_text(encoding="utf8"))
        if not isinstance(data, dict):
            raise ValueError("expected a JSON object")
        answer = certify(data.get("reference"), data.get("pairs"), args.candidate)
    except (ValueError, OSError) as e:
        parser.error(str(e))
    answer["gap"] = str(answer["gap"])
    print(json.dumps(answer, indent=2))
    if not answer["stable"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
