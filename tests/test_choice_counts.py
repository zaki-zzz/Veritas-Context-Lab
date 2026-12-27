"""Synthetic checks for exact counts of winners over all perfect matchings."""

import random
import unittest
from itertools import combinations

from veritas.choice_coverage import winner_counts


def matchings(options):
    """Pair the smallest remaining index once with each possible partner."""
    if not options:
        yield ()
        return
    first, *rest = options
    for pos, other in enumerate(rest):
        for tail in matchings(rest[:pos] + rest[pos + 1 :]):
            yield ((first, other),) + tail


def exhaustive_counts(reference, pairs):
    # Binary floats have power-of-two denominators. All divide the largest.
    # Convert each addend to integer units before doing any sums.
    values = reference + [v for _, _, x, y in pairs for v in (x, y)]
    scale = max(v.as_integer_ratio()[1] for v in values)

    def units(value):
        numerator, denominator = value.as_integer_ratio()
        return numerator * (scale // denominator)

    deltas = {(i, j): (units(x), units(y)) for i, j, x, y in pairs}
    base = list(map(units, reference))
    counts = [0] * len(base)
    for schedule in matchings(range(len(base))):
        scores = base.copy()
        for i, j in schedule:
            x, y = deltas[i, j]
            scores[i] += x
            scores[j] += y
        counts[scores.index(max(scores))] += 1
    return tuple(counts)


class WinnerCountTests(unittest.TestCase):
    def test_exact_addition_breaks_rounded_tie(self):
        large = float(2**53)
        self.assertEqual(large + 1.0, large)
        self.assertEqual(winner_counts([large, large], [(0, 1, 0.0, 1.0)]), (0, 1))
        # The stored binary values of 0.1 and 0.2 sum to more than stored 0.3.
        self.assertEqual(winner_counts([0.3, 0.1], [(0, 1, 0.0, 0.2)]), (0, 1))

    def test_all_ties_select_lowest_index_once_per_matching(self):
        for k, total in [(2, 1), (4, 3), (6, 15), (8, 105)]:
            with self.subTest(k=k):
                pairs = [(i, j, 0.0, 0.0) for i, j in combinations(range(k), 2)]
                expected = (total,) + (0,) * (k - 1)
                self.assertEqual(exhaustive_counts([0.0] * k, pairs), expected)
                self.assertEqual(winner_counts([0.0] * k, pairs), expected)

    def test_ties_within_and_across_pairs_ignore_row_order(self):
        # 01|23 ties 0, 1 and 3. 02|13 ties 1 and 2. 03|12 selects 3.
        pairs = [
            (0, 1, 9.0, 9.0), (2, 3, 0.0, 9.0),
            (0, 2, 1.0, 6.0), (1, 3, 6.0, 0.0),
            (0, 3, 1.0, 8.0), (1, 2, 0.0, 3.0),
        ]
        for rows in (pairs, pairs[::-1], pairs[1:] + pairs[:1]):
            self.assertEqual(winner_counts([0.0] * 4, rows), (1, 1, 0, 1))

    def test_random_complete_graphs_against_integer_enumeration(self):
        rng = random.Random(7401)
        pool = (-2.0, -0.3, -0.25, 0.0, 0.1, 0.2, 0.25, 2.0)
        for k in (2, 4, 6, 8):
            for trial in range(32):
                with self.subTest(k=k, trial=trial):
                    reference = rng.choices(pool, k=k)
                    pairs = [
                        (i, j, rng.choice(pool), rng.choice(pool))
                        for i, j in combinations(range(k), 2)
                    ]
                    rng.shuffle(pairs)
                    expected = exhaustive_counts(reference, pairs)
                    actual = winner_counts(reference, pairs)
                    self.assertIsInstance(actual, tuple)
                    self.assertTrue(all(type(n) is int for n in actual))
                    self.assertEqual(actual, expected)

    def test_missing_or_duplicate_edge(self):
        pairs = [(i, j, 0.0, 0.0) for i, j in combinations(range(4), 2)]
        for invalid in (pairs[:-1], pairs + pairs[:1], pairs[:-1] + pairs[:1]):
            with self.subTest(rows=len(invalid)), self.assertRaises(ValueError):
                winner_counts([0.0] * 4, invalid)
