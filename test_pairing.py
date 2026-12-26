"""Exact ranking and matching checks on synthetic candidate scores."""
from collections import Counter
from itertools import combinations
import math
import unittest

from veritas.pairing import analyze, schedules


def zeros():
    return {p: [0.0, 0.0] for p in combinations(range(10), 2)}


class PairingTests(unittest.TestCase):
    def test_matchings_cover_each_candidate_once(self):
        for fixed, count, frequency in [(True, 120, 24), (False, 945, 105)]:
            with self.subTest(fixed=fixed):
                seen, edges = set(), Counter()
                for row in schedules(fixed=fixed):
                    self.assertIsInstance(row, tuple)
                    self.assertEqual(len(row), 5)
                    self.assertEqual(sorted(x for pair in row for x in pair), list(range(10)))
                    for i, j in row:
                        self.assertLess(i, j)
                        if fixed:
                            self.assertTrue(i < 5 <= j)
                    seen.add(tuple(sorted(row)))
                    edges.update(row)
                self.assertEqual(len(seen), count)
                self.assertEqual(edges, Counter({(i, j): frequency for i, j in zeros()
                                                 if not fixed or i < 5 <= j}))

    def check_flags(self, result, *, changed=False, reversal=False, robust=False,
                    correct_changed=False, tie=False, varying=False):
        for key, expected in [("changed", changed), ("reversal", reversal), ("robust", robust),
                              ("correct_changed", correct_changed), ("tie", tie),
                              ("varying", varying)]:
            self.assertIs(result[key], expected, key)

    def test_universal_tie_is_one_winner_set(self):
        result = analyze([0.0] * 10, zeros(), 9)
        self.assertEqual(result["counts"], {tuple(range(10)): 120})
        self.check_flags(result, tie=True)

    def test_tie_changes_membership_without_strict_reversal(self):
        reference = [1.0] + [-5.0] * 8 + [0.0]
        pairs = zeros()
        pairs[3, 9] = [0.0, 1.0]  # Candidate 9 joins candidate 0 via the second slot.
        for correct in (0, 9):
            result = analyze(reference, pairs, correct)
            self.assertEqual(result["counts"], {(0,): 96, (0, 9): 24})
            self.check_flags(result, changed=True, tie=True, varying=True,
                             correct_changed=(correct == 9))

    def test_reversal_below_a_constant_winner(self):
        pairs = zeros()
        pairs[1, 5] = [-2.0, 0.0]
        result = analyze([10.0, 1.0, 0.0] + [-5.0] * 7, pairs, 1)
        self.assertEqual(result["counts"], {(0,): 120})
        self.check_flags(result, reversal=True, robust=True, varying=True)

    def test_both_margins_must_exceed_threshold(self):
        for lead, loss, robust in [(1e-6, 1e-6, False), (2e-6, 1e-7, False),
                                   (1e-7, 2e-6, False), (2e-6, 2e-6, True)]:
            with self.subTest(lead=lead, loss=loss):
                pairs = zeros()
                pairs[0, 5] = [-(lead + loss), 0.0]
                result = analyze([lead, 0.0] + [-1.0] * 8, pairs, 0)
                self.assertEqual(result["counts"], {(0,): 96, (1,): 24})
                self.check_flags(result, changed=True, reversal=True, robust=robust,
                                 correct_changed=True, varying=True)

    def test_two_disjoint_events_use_joint_matching_counts(self):
        pairs = zeros()
        pairs[0, 5] = [-3.5, 0.0]
        pairs[1, 6] = [-1.5, 0.0]
        # Candidate 2 wins only if both special edges occur (3! or 5!! matchings).
        for fixed, expected in [(True, (96, 18, 6)), (False, (840, 90, 15))]:
            result = analyze([3.0, 2.0, 1.0] + [-5.0] * 7, pairs, 2, fixed=fixed)
            self.assertEqual(result["counts"], {(i,): n for i, n in enumerate(expected)})
            self.check_flags(result, changed=True, reversal=True, robust=True,
                             correct_changed=True, varying=True)

    def test_exact_addition_preserves_leads_lost_by_float_rounding(self):
        big = float(2**53)
        self.assertEqual(big + 0.5, big + 0.25)
        pairs = zeros()
        for j in range(5, 10):
            pairs[1, j] = [0.25, 0.0]
        pairs[0, 5] = [0.5, 0.0]
        result = analyze([big, big] + [0.0] * 8, pairs, 0)
        self.assertEqual(result["counts"], {(0,): 24, (1,): 96})
        self.check_flags(result, changed=True, reversal=True, robust=True,
                         correct_changed=True, varying=True)

    def test_bad_inputs_including_pairs_unused_by_fixed_schedules(self):
        reference = [0.0] * 10
        missing = zeros()
        del missing[0, 1]
        cases = [(reference, missing, 0), (reference[:-1], zeros(), 0),
                 (reference + [0.0], zeros(), 0), (reference, zeros(), -1),
                 (reference, zeros(), 10)]
        for value in (math.nan, math.inf, -math.inf):
            cases.append((reference[:-1] + [value], zeros(), 0))
            cases.append((reference, {**zeros(), (0, 1): [0.0, value]}, 0))
        for wrong in ([0.0], [0.0, 0.0, 0.0]):
            cases.append((reference, {**zeros(), (0, 5): wrong}, 0))
        for index, args in enumerate(cases):
            with self.subTest(case=index), self.assertRaises(ValueError):
                analyze(*args)
