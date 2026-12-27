import random
import unittest
from itertools import combinations

from proof_case import matchings, oracle
from veritas.loss_frequency import frequency


class FrequencyTests(unittest.TestCase):
    def test_minimum_positive_mass(self):
        # The default leader 0 loses only when both (0,2) and (1,3) appear.
        edges = [[a, b, 1 if (a, b) == (0, 2) else 2 if a == 0 else
                  1.5 if (a, b) == (1, 3) else 0, 0]
                 for a, b in combinations(range(10), 2)]
        self.assertEqual(frequency([0]*10, edges),
                         dict(candidate=0, total=945, wins=930, losses=15, ties=0))

    def test_ties_and_direct_partner(self):
        self.assertEqual(frequency([0, 0], [[0, 1, 0, 0]]),
                         dict(candidate=0, total=1, wins=0, losses=0, ties=1))
        self.assertEqual(frequency([0, 1], [[0, 1, 0, 0]], 0)["losses"], 1)
        edges = [[i, j, 0, int((i, j) == (0, 9))]
                 for i, j in combinations(range(10), 2)]
        self.assertEqual(frequency([0]*10, edges),
                         dict(candidate=0, total=945, wins=0, losses=105, ties=840))

    def test_small_graphs_every_target(self):
        rng = random.Random(111)
        for n in (2, 4, 6, 8):
            schedules = list(matchings(range(n)))
            for _ in range(8):
                base = [rng.randrange(-3, 3) for _ in range(n)]
                edges = [[a, b, rng.randrange(-3, 3), rng.randrange(-3, 3)]
                         for a, b in combinations(range(n), 2)]
                for target in range(n):
                    gaps = []
                    oracle(base, edges, schedules, target,
                           observe=lambda _, g: gaps.append(g))
                    r = frequency(base, edges, target)
                    self.assertEqual((r["wins"], r["losses"], r["ties"]),
                                     (sum(x > 0 for x in gaps), sum(x < 0 for x in gaps),
                                      gaps.count(0)))

    def test_preserve_low_bit(self):
        self.assertEqual(frequency([1, 1], [[0, 1, 0, 2**-60]], 0)["losses"], 1)

    def test_invalid_inputs(self):
        for ref, pairs in (([0]*18, []), ([1, 2], []),
                           ([0, 0], [[0, 1, float("nan"), 1]])):
            with self.assertRaises(ValueError):
                frequency(ref, pairs)
