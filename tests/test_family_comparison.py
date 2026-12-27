"""Tests for paired overlap, including strict versus tied outcomes."""
from itertools import combinations
import unittest

from veritas.family_comparison import flags, overlap


def record(qid, conditional):
    pairs = [[i, j, -3., conditional if (i, j) == (0, 2) else -4.]
             for i, j in combinations(range(4), 2)]
    return dict(meta=dict(qid=qid), reference=[-3.] * 4, pairs=pairs)


class PairedChecks(unittest.TestCase):
    adjacent = ((0, 1), (2, 3))
    alternative = ((0, 2), (1, 3))

    def test_tied_leader_has_no_strict_loss(self):
        self.assertEqual(flags(record(1, -3.), [self.adjacent]), (False, False))

    def test_strict_loss_can_be_visible_or_missed(self):
        item = record(1, -2.)
        self.assertEqual(flags(item, [self.adjacent]), (True, True))
        self.assertEqual(flags(item, [self.alternative]), (True, False))

    def test_pairing_and_asymmetric_marginals(self):
        left = [record(i, x) for i, x in enumerate([-2., -3., -3., -3., -2.])]
        right = [record(i, x) for i, x in enumerate([-3., -3., -2., -2., -2.])]
        result = overlap(left, right, [self.alternative])
        self.assertEqual(result["strict_losses"], dict(both=1, qwen_only=1, smol_only=2, neither=1))
        self.assertEqual(result["missed_by_wheel"]["neither"], 5)
        for bad in (right[::-1], right[:3], right + right[:1]):
            with self.assertRaises(ValueError):
                overlap(left, bad, [self.adjacent])
        with self.assertRaises(ValueError):
            overlap(left * 2, right * 2, [self.adjacent])
