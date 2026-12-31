"""Exact tail and layout neighborhood checks."""
from collections import Counter
from fractions import Fraction
from itertools import product
import json
import unittest

from veritas import paired_threshold as pt


class ThresholdCheck(unittest.TestCase):
    def test_binary_paths(self):
        for n in range(9):
            outcomes = [sum(bits) for bits in product((0, 1), repeat=n)]
            for b in range(n + 1):
                expected = Fraction(sum(x >= b for x in outcomes), len(outcomes))
                self.assertEqual(pt.pvalue(b, n-b), expected)
        self.assertTrue(pt.reject(5, 0))
        self.assertFalse(pt.reject(6, 1))
        self.assertFalse(pt.reject(0, 0))
        self.assertFalse(pt.reject(0, 1000))
        self.assertTrue(pt.reject(1000, 0))
        for b, c in [(True, 1), (1.0, 1), (-1, 2), (501, 500)]:
            with self.assertRaises(ValueError):
                pt.pvalue(b, c)

    def test_directed_pairs(self):
        count, unique = Counter(), set()
        preserved = 0
        for start, end, fixed in pt.changes():
            old, new = pt.GRID[start], pt.GRID[end]
            self.assertEqual(len(set(old) & set(new)), 3)
            self.assertEqual(fixed, [i for i, _ in old] == [i for i, _ in new])
            preserved += fixed
            count[start] += 1
            unique.add((start, end))
        self.assertEqual(set(count.values()), {20})
        self.assertEqual(len(unique), 18900)
        self.assertEqual(preserved, 6300)
        self.assertEqual(unique, {(j, i) for i, j in unique})

    def test_same_scores(self):
        study = pt.replay()
        self.assertEqual((study["shared"], study["shared_rejections"]), (945, 749))
        for key, before, after, count, same, flip, origins in (
                ("all", 120, 225, 264600, 119472, 114, 20),
                ("fixed_rows", 150, 123, 88200, 39676, 49, 18)):
            result = study[key]
            self.assertEqual([result[k] for k in ("comparisons", "same_scores",
                                                   "same_scores_changed", "origins")],
                             [count, same, flip, origins])
            example = result["example"]
            self.assertEqual((example["start"], example["end"]), (before, after))
            for t in ("before", "after"):
                x = example[t]
                self.assertEqual((x["fp"], x["int8"]), (159, 134))
                self.assertEqual(x["reject"], t == "after")
                self.assertEqual(x["b"] + x["c"], 213 if t == "after" else 215)

    def test_corrupt_aggregate(self):
        raw = json.loads(pt.DATA.read_bytes())
        raw["cells"][0][0][0] = raw["fp"][0] + 1
        with self.assertRaises(ValueError):
            pt.validate(raw)
