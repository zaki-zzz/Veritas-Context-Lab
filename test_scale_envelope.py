from fractions import Fraction
from itertools import combinations
from unittest import TestCase

from veritas.scale_envelope import bounds, counterexample, decision


class EnvelopeTests(TestCase):
    def test_independent_subset_enumeration(self):
        rows = [[0,0], [2,2], [2,0], [0,4], [1,3], [5,6], [4,6], [6,6]]
        for b in range(1, len(rows)+1):
            values = [[] for r in rows]
            for group in combinations(range(len(rows)), b):
                peak = max(max(rows[i]) for i in group)
                s = Fraction(peak,255) if peak else Fraction(1)
                for i in group:
                    x,y = rows[i]
                    values[i].append((round(x/s) - 2*round(y/s))*s)
            self.assertEqual(bounds(rows,[1,-2],b), [(min(v),max(v)) for v in values])

    def test_counterexample(self):
        self.assertEqual(counterexample(), {"singleton_max":"2","batch3_max":"511/255",
                                            "outside_singleton_range":True})

    def test_unresolved_includes_ties(self):
        self.assertEqual(decision([(4,6),(1,4)],0), "unresolved")
        self.assertEqual(decision([(5,6),(1,4)],0), "certified")
        self.assertEqual(bounds([[0],[0]],[1],2), [(0,0)]*2)

    def test_unsupported(self):
        for args in (([[-1]], [1], 1), ([[1]], [1], 2), ([[1]], [0,1], 1),
                     ([[True]], [1], 1), ([[0]], [1], True)):
            with self.assertRaises(ValueError):
                bounds(*args)
