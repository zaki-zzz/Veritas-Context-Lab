"""Compare certificates with exhaustive, exact scoring of whole legal assignments."""
from fractions import Fraction
from itertools import permutations
import math
import random
import unittest

from veritas.partner_guard import certify


def enumerate_scores(reference, rows):
    n = len(reference) // 2
    outcomes = {}
    for partners in permutations(range(n, 2 * n)):
        scores = list(map(Fraction, reference))
        for i, j, left, right in rows:
            if partners[i] == j:
                scores[i] += Fraction(left)
                scores[j] += Fraction(right)
        outcomes[partners] = tuple(scores)
    return outcomes


class PartnerGuardTests(unittest.TestCase):
    def check_certificate(self, reference, rows, candidate=None):
        outcomes = enumerate_scores(reference, rows)
        if candidate is None:
            default = next(iter(outcomes.values()))  # permutations starts in ascending order
            candidate = default.index(max(default))
            result = certify(reference, rows)
        else:
            result = certify(reference, rows, candidate=candidate)
        rivals = set(range(len(reference))) - {candidate}
        worst = min(s[candidate] - max(s[j] for j in rivals) for s in outcomes.values())
        self.assertIs(type(result["candidate"]), int)
        self.assertEqual(result["candidate"], candidate)
        self.assertIsInstance(result["gap"], Fraction)
        self.assertEqual(result["gap"], worst)
        self.assertIs(result["stable"], worst > 0)

        partners, rival = result["partners"], result["rival"]
        self.assertIsInstance(partners, tuple)
        self.assertTrue(all(type(x) is int for x in partners))
        self.assertIn(partners, outcomes)
        self.assertIs(type(rival), int)
        self.assertIn(rival, rivals)
        scores = outcomes[partners]
        self.assertEqual(scores[rival], max(scores[j] for j in rivals))
        self.assertEqual(scores[candidate] - scores[rival], worst)
        return result

    def test_shared_partner_cannot_supply_both_extremes(self):
        # Candidate 0 can score as little as 4, and rival 1 as much as 6.
        # Both require partner 2. The feasible margins are 4-2 and 10-6.
        rows = [[0, 2, 4, 0], [0, 3, 10, 0], [1, 2, 6, 0], [1, 3, 2, 0]]
        left = self.check_certificate([0, 0, -20, -20], rows)
        self.assertEqual(left["gap"], 2)
        swapped = [[j - 2, i + 2, y, x] for i, j, x, y in rows]
        right = self.check_certificate([-20, -20, 0, 0], swapped, 2)
        self.assertEqual(right["gap"], 2)

    def test_opposite_slots_must_agree_on_whether_they_are_paired(self):
        rows = [[0, 2, 4, 2], [0, 3, 10, 0], [1, 2, 0, 6], [1, 3, 0, 0]]
        self.assertEqual(self.check_certificate([0, -20, 0, -20], rows)["gap"], 2)
        self.assertEqual(self.check_certificate([0, -20, 0, -20], rows, 2)["gap"], -4)

    def test_tied_winners_and_arbitrary_valid_witness(self):
        rows = [[i, j, 1, 1] for i in range(3) for j in range(3, 6)]
        result = self.check_certificate([-1] * 6, rows)
        self.assertEqual(result["candidate"], 0)
        self.assertIs(result["stable"], False)
        self.check_certificate([-1] * 6, rows, 5)

    def test_single_pair_preserves_small_exact_lead(self):
        big = float(2**53)
        result = self.check_certificate([big, big], [[0, 1, 0.25, 0.5]])
        self.assertEqual(result["candidate"], 1)
        self.assertEqual(result["gap"], Fraction(1, 4))

    def test_all_candidates_against_seeded_enumeration(self):
        rng = random.Random(20261226)
        for n in range(1, 6):
            for trial in range(4):
                reference = [rng.randint(-5, 5) / 8 for _ in range(2 * n)]
                rows = [[i, j, rng.randint(-9, 9) / 4, rng.randint(-9, 9) / 4]
                        for i in range(n) for j in range(n, 2 * n)]
                rng.shuffle(rows)
                for candidate in [None, *range(2 * n)]:
                    with self.subTest(n=n, trial=trial, candidate=candidate):
                        self.check_certificate(reference, rows, candidate)

    def test_reject_invalid_inputs(self):
        ref = [0, 0, 0, 0]
        rows = [[i, j, 0, 0] for i in range(2) for j in range(2, 4)]
        bad = [([], [], None), (ref[:-1], rows, None), (ref, rows[:-1], None),
               (ref, rows + [rows[0]], None), (ref, rows, -1), (ref, rows, 4)]
        for row in [rows[1], [-1, 2, 0, 0], [2, 3, 0, 0], [0, 1, 0, 0],
                    [0, 4, 0, 0], [0, 2, 0], [0, 2, 0, 0, 0]]:
            bad.append((ref, [row, *rows[1:]], None))
        for value in [math.inf, -math.inf, math.nan]:
            bad.append(([value, 0, 0, 0], rows, None))
            for slot in (2, 3):
                row = rows[0].copy()
                row[slot] = value
                bad.append((ref, [row, *rows[1:]], None))
        for index, args in enumerate(bad):
            with self.subTest(case=index), self.assertRaises(ValueError):
                certify(*args)
