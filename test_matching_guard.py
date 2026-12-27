"""Exhaustive checks over independent, asymmetric and tied edge weights."""
import unittest
from fractions import Fraction
from itertools import combinations
from random import Random

from proof_case import matchings, oracle
from veritas.matching_guard import certify


class GuardTest(unittest.TestCase):
    def test_all_targets(self):
        rng = Random(27122026)
        for k, count in ((2, 1), (4, 3), (6, 15), (8, 105)):
            schedules = list(matchings(range(k)))
            self.assertEqual(len(set(schedules)), count)
            for _ in range(50 if k == 8 else 5):
                ref = [rng.randrange(-3, 4) for _ in range(k)]
                pairs = [[a, b, rng.randrange(-9,10)/10, rng.randrange(-9,10)/10]
                         for a,b in combinations(range(k),2)]
                for c in range(k):
                    oracle(ref, pairs, schedules, c)
                    self.assertEqual(certify(ref, pairs, c), certify(ref, pairs[::-1], c))

    def test_tie_partner_and_small_gap(self):
        self.assertFalse(certify([0,0], [[0,1,1,1]])["stable"])
        a = certify([2**54, 2**54], [[0,1,0.125,0]])
        self.assertEqual((a["gap"], a["rival"]), (Fraction(1,8), 1))
        self.assertEqual(certify([0,1], [[0,1,0,0]], 0)["gap"], -1)

    def test_malformed(self):
        rows = [[a,b,0,0] for a,b in combinations(range(4),2)]
        for bad in (rows[:-1], rows[:-1]+rows[:1], rows[:-1]+[[3,2,0,0]],
                    rows[:-1]+[[2,3,float("inf"),0]], rows[:-1]+[[2,3,True,0]]):
            with self.assertRaises(ValueError):
                certify([0]*4, bad)
        for c in (-1, 4, True, 1.0):
            with self.assertRaises(ValueError):
                certify([0]*4, rows, c)
        with self.assertRaises(ValueError):
            certify([0]*3, rows[:3])
