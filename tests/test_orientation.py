"""Exact solver checks with asymmetric scores, all targets and malformed runs."""
from copy import deepcopy
from fractions import Fraction
from itertools import permutations, product
from pathlib import Path
from random import Random
import unittest

from proof_case import matchings
from veritas import orientation as o
from veritas.matching_guard import certify_ordered

ROOT = Path(__file__).resolve().parents[1] / "evidence"


class Orders(unittest.TestCase):
    def test_all_targets(self):
        rng = Random(127)
        for size in (2, 4, 6, 8):
            ref = [rng.randint(-2, 2) for _ in range(size)]
            table = {e: tuple(rng.randrange(-10, 11)/10 for _ in e)
                     for e in permutations(range(size), 2)}
            rows = [[*edge, x, y] for edge, (x, y) in table.items()]
            expected = [None] * size
            for m in matchings(range(size)):
                for edges in product(*[(e, e[::-1]) for e in m]):
                    values = ref[:]
                    for pair in edges:
                        for i, value in zip(pair, table[pair]):
                            values[i] += Fraction(value)
                    for target in range(size):
                        margin = values[target] - max(values[:target] + values[target+1:])
                        if expected[target] is None or expected[target] > margin:
                            expected[target] = margin
            for t in range(size):
                result = certify_ordered(ref, rows, t)
                self.assertEqual(result["gap"], expected[t])
                self.assertEqual(result, certify_ordered(ref, rows[::-1], t))
                self.assertEqual(sorted(i for edge in result["matching"] for i in edge),
                                 list(range(size)))

    def test_controls(self):
        data = o.controls()
        self.assertEqual(data["reversal"]["fixed"], "3")
        self.assertEqual(data["reversal"]["ordered"], "-7/2")
        self.assertIn((9, 0), data["reversal"]["witness"])
        self.assertEqual(data["coupled"]["ordered"], "1/4")
        self.assertFalse(data["coupled"]["new_loss"])

    def test_direction_schema(self):
        good = [[0, 1, 0, -1], [1, 0, 0, 0]]
        self.assertEqual(certify_ordered([0, 0], good)["gap"], 0)
        for bad in (good[:1], [good[0]]*2, [good[0], [1, 1, 1, 0]],
                    [good[0], [1, 0, float("nan"), 0]], [good[0], [True, 0, 0, 0]]):
            with self.assertRaises(ValueError):
                certify_ordered([0, 0], bad)

    def test_receipt_identity(self):
        for name, tag in zip(o.MODELS, ("int8", "fp32", "smol")):
            with (ROOT / f"calibration-{tag}.jsonl").open("rb") as f:
                plan = dict(o.read(f.readline()), model=name, schema="ordered-pairs/1",
                            cpu=dict(model="simulated", flags=[]))
                first = o.read(f.readline())
            o.check_plan(plan, name)
            other = dict(plan, model="other")
            with self.assertRaises(ValueError):
                o.check_plan(other, name)
            # Two copies of archived scores test the symmetric case only.
            block = dict(forward=first, reverse=deepcopy(first))
            o.check_row(block, plan["tokens"][0], plan["process"])
            self.assertFalse(o.inspect(block)["changed_minimum"])
            block["reverse"]["prefix"] = "a"*64
            with self.assertRaisesRegex(ValueError, "prefix or cache"):
                o.check_row(block, plan["tokens"][0], plan["process"])
