"""Synthetic exhaustive checks of the best attainable one-row target margin."""

from fractions import Fraction
from itertools import combinations
import random
import unittest

from veritas.solo_reachability import best_margin


def schedules(vertices):
    if not vertices:
        yield ()
        return
    first, *rest = vertices
    for pos, partner in enumerate(rest):
        for tail in schedules(rest[:pos] + rest[pos + 1:]):
            yield ((first, partner),) + tail


def integer_table(reference, pairs):
    # Each binary float's denominator divides the largest denominator.
    values = reference + [v for _, _, x, y in pairs for v in (x, y)]
    scale = max(v.as_integer_ratio()[1] for v in values)

    def units(value):
        num, den = value.as_integer_ratio()
        return num * (scale // den)

    table = {(i, j): (units(reference[i]) + units(x), units(reference[j]) + units(y))
             for i, j, x, y in pairs}
    return scale, table


def scores(table, matching):
    result = [None] * (2 * len(matching))
    for i, j in matching:
        result[i], result[j] = table[i, j]
    return result


def margin(values, target):
    ranking = sorted(range(len(values)), key=lambda i: -values[i])
    rival = next(i for i in ranking if i != target)
    return values[target] - values[rival], rival


def flat_pairs(k):
    return [[i, j, -1.0, -1.0] for i, j in combinations(range(k), 2)]


class SoloReachabilityTests(unittest.TestCase):
    def check_witness(self, result, target, k, scale, table, optimum, reachable):
        self.assertEqual(set(result), {"gap", "rival", "matching", "reachable"})
        self.assertIsInstance(result["gap"], Fraction)
        self.assertIs(type(result["rival"]), int)
        self.assertEqual((result["gap"], result["rival"]),
                         (Fraction(optimum[0], scale), optimum[1]))
        self.assertIs(result["reachable"], reachable)
        witness = result["matching"]
        self.assertIsInstance(witness, tuple)
        for edge in witness:
            self.assertIsInstance(edge, tuple)
            self.assertIn(edge, table)
        self.assertEqual(sorted(i for pair in witness for i in pair), list(range(k)))
        replay = scores(table, witness)
        self.assertEqual(margin(replay, target), optimum)
        self.assertEqual(replay.index(max(replay)) == target, reachable)

    def test_all_targets_against_exhaustive_integer_scores(self):
        rng = random.Random(7603)
        pool = [-3.0, -2.0, -1.0, -0.3, -0.25, -0.1, -2.0**-70]
        for k, total in ((2, 1), (4, 3), (6, 15), (8, 105), (10, 945)):
            for trial in range(2 if k == 10 else 8):
                ref = rng.choices(pool, k=k)
                pairs = [[i, j, *rng.choices(pool, k=2)] for i, j in combinations(range(k), 2)]
                scale, table = integer_table(ref, pairs)
                outcomes = [scores(table, m) for m in schedules(range(k))]
                self.assertEqual(len(outcomes), total)
                shuffled = pairs.copy()
                rng.shuffle(shuffled)
                for target in range(k):
                    with self.subTest(k=k, trial=trial, target=target):
                        optimum = max(margin(s, target) for s in outcomes)
                        reachable = any(s.index(max(s)) == target for s in outcomes)
                        result = best_margin(ref, pairs, target)
                        self.check_witness(result, target, k, scale, table, optimum, reachable)
                        self.assertEqual(best_margin(ref, shuffled, target), result)

    def test_maximize_rival_index_across_ties_not_within_a_matching(self):
        # Target 1 ties 0 in 01|23. In 02|13 it ties both 2 and 3, so the
        # strongest rival is 2. The third matching strictly defeats 1.
        pairs = [
            [0, 1, -1.0, -1.0], [2, 3, -2.0, -2.0],
            [0, 2, -2.0, -1.0], [1, 3, -1.0, -1.0],
            [0, 3, -2.0, -1.0], [1, 2, -2.0, -2.0],
        ]
        ref = [-1.0] * 4
        scale, table = integer_table(ref, pairs)
        result = best_margin(ref, pairs, 1)
        self.check_witness(result, 1, 4, scale, table, (0, 2), True)

    def test_tiny_difference_never_rounds_to_a_tie(self):
        tiny = 2.0**-80
        self.assertEqual(-1.0 - tiny, -1.0)
        ref, pairs = [-1.0, -1.0], [[0, 1, -2 * tiny, -tiny]]
        scale, table = integer_table(ref, pairs)
        for target, gap in ((0, -1), (1, 1)):
            result = best_margin(ref, pairs, target)
            self.check_witness(result, target, 2, scale, table, (gap, 1 - target), target == 1)

    def test_large_even_sizes_all_ties(self):
        for k in (12, 14, 16):
            ref, pairs = [-1.0] * k, flat_pairs(k)
            scale, table = integer_table(ref, pairs)
            for target, rival in ((0, 1), (k - 1, 0)):
                with self.subTest(k=k, target=target):
                    result = best_margin(ref, pairs, target)
                    self.check_witness(result, target, k, scale, table, (0, rival), target == 0)

    def test_invalid_sizes_and_targets(self):
        for k in (0, 1, 3, 15, 18):
            with self.subTest(k=k), self.assertRaises(ValueError):
                best_margin([-1.0] * k, flat_pairs(k), 0)
        for target in (-1, 4, 1.0, True, None):
            with self.subTest(target=target), self.assertRaises(ValueError):
                best_margin([-1.0] * 4, flat_pairs(4), target)

    def test_missing_duplicate_reversed_or_invalid_edge(self):
        pairs = flat_pairs(4)
        for bad in (pairs[:-1], pairs + pairs[:1], pairs[:-1] + pairs[:1],
                    pairs[:-1] + [[3, 2, -1.0, -1.0]],
                    pairs[:-1] + [[2, 2, -1.0, -1.0]],
                    pairs[:-1] + [[2, 4, -1.0, -1.0]]):
            with self.subTest(last=bad[-1], size=len(bad)), self.assertRaises(ValueError):
                best_margin([-1.0] * 4, bad, 1)

    def test_nonfinite_scores_on_other_candidates(self):
        for bad in (float("nan"), float("inf"), -float("inf")):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                best_margin([-1.0] * 3 + [bad], flat_pairs(4), 0)
            for column in (2, 3):
                pairs = flat_pairs(4)
                pairs[-1][column] = bad
                with self.subTest(value=bad, column=column), self.assertRaises(ValueError):
                    best_margin([-1.0] * 4, pairs, 0)


class ArchivedExamples(unittest.TestCase):
    def test_unanimous_pairing_can_exclude_the_solo_target(self):
        from veritas.solo_reachability import one
        for index, target, paired in [(468, "C", "B"), (722, "B", "C")]:
            row = one("qwen", index)
            self.assertEqual(row["target_letter"], target)
            self.assertEqual(row["wins_by_letter"][paired], 945)
            self.assertEqual(row["target_wins"], 0)
            self.assertTrue(row["unanimous"])
            self.assertFalse(row["reachable"])
            self.assertLess(row["gap"], 0)

    def test_nonunanimous_exclusion_is_not_a_tie(self):
        from veritas.solo_reachability import one
        row = one("qwen", 287)
        self.assertEqual(row["target_letter"], "J")
        self.assertEqual((row["wins_by_letter"]["B"], row["wins_by_letter"]["E"]), (675, 270))
        self.assertFalse(row["unanimous"])
        self.assertFalse(row["reachable"])
        self.assertLess(row["gap"], 0)

    def test_item_outside_archive(self):
        from veritas.solo_reachability import one
        for index in (0, 1001):
            with self.assertRaises(ValueError):
                one("qwen", index)
