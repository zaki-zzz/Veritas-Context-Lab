from fractions import Fraction
import random
import unittest

from proof_case import verify_traces
from veritas.layer_traces import traces
from veritas.scale_envelope import bounds


class LayerTraceTests(unittest.TestCase):
    def test_each_peak_needs_a_slot(self):
        rows = [[1, 0], [0, 4], [5, 0]]
        maps = [[[0, 1]], [[1]]]
        self.assertEqual(set(traces(rows, maps, 2, 0)), {(4, 4), (5, 0)})
        self.assertEqual(traces(rows, maps, 3, 0), {(5, 4): (0, (0, 1, 2))})
        self.assertIn((5, 4), traces(rows, maps, 2, 1))

    def test_tie_can_save_a_slot(self):
        rows = [[1, 0], [0, 4], [5, 0], [5, 4]]
        maps = [[[0, 1]], [[1]]]
        self.assertEqual(traces(rows, maps, 2, 0)[5, 4][1], (0, 3))

    def test_zero_and_duplicate_ids(self):
        rows = [[0], [0], [0]]
        self.assertEqual(traces(rows, [[[1]], [[-1]]], 2, 2), {(0, 0): (0, (0, 2))})
        verify_traces([[1], [1], [2]], [[[-1]], [[5]]], 2)

    def test_ties_to_even(self):
        # 1 and 3 round to codes 0 and 2 when the step is 2.
        rows = [[1, 3], [510, 0]]
        self.assertEqual(traces(rows, [[[1, 1]]], 2, 0)[510,][0], 4)

    def test_one_layer_agrees_with_projection(self):
        rows = [[4, 4], [6, 0], [0, 7]]
        for size in [1, 2, 3]:
            for i, interval in enumerate(bounds(rows, [1, 1], size)):
                values = [v for v, _ in traces(rows, [[[1, 1]]], size, i).values()]
                self.assertEqual((min(values), max(values)), interval)
        self.assertIn((7, Fraction(2044, 255)), traces(rows, [[[1, 1]], [[1]]], 3, 0))

    def test_every_small_subset(self):
        rng = random.Random(2701)
        for depth in range(1, 5):
            for n in range(2, 8):
                rows = [[rng.randrange(6) for _ in range(3)] for _ in range(n)]
                maps = [[[rng.randrange(-2, 3) for _ in range(3)] for _ in range(3)]
                        for _ in range(depth)]
                for b in range(1, n+1):
                    verify_traces(rows, maps, b)

    def test_invalid(self):
        for rows, layers, batch, target in [
                ([], [[[1]]], 1, 0), ([[0], [1, 2]], [[[1]]], 1, 0),
                ([[1]], [], 1, 0), ([[1]], [[[1]]]*5, 1, 0),
                ([[True]], [[[1]]], 1, 0), ([[-1]], [[[1]]], 1, 0),
                ([[1]], [[[1]], [[1, 2]]], 1, 0), ([[1]], [[[1.0]]], 1, 0),
                ([[1]], [[[1]]], True, 0), ([[1]], [[[1]]], 2, 0),
                ([[1]], [[[1]]], 1, -1), ([[1]], [[[1]]], 1, False)]:
            with self.assertRaises(ValueError):
                traces(rows, layers, batch, target)
