import copy
from pathlib import Path
import unittest
from unittest.mock import patch

from veritas import adjacent_precision as a


class PrecisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = Path("evidence/calibration-int8.jsonl").read_bytes().splitlines()
        cls.plan = a.read(raw[0])
        cls.rows = [a.read(line) for line in raw[1:3]]
        for row in cls.rows:
            row["pairs"] = [edge for edge in row["pairs"] if tuple(edge[:2]) in a.PAIRS]

    def check(self, row):
        a.validate(row, self.plan["tokens"][row["meta"]["index"]-1], self.plan["process"])

    def test_odd_even(self):
        for row in self.rows:
            self.check(row)
            wrong = copy.deepcopy(row)
            wrong["pairs"].reverse()
            wrong["repeat"] = wrong["pairs"][0]
            with self.assertRaisesRegex(ValueError, "adjacent order"):
                self.check(wrong)

    def test_reject_changes(self):
        for field, val in (("repeat", []), ("after", "0"*64), ("pairs", []),
                           ("reference", [-1.]*10), ("elapsed_ms", False)):
            with self.assertRaises(ValueError):
                self.check(dict(self.rows[0], **{field: val}))

    def test_exact_tie_and_subnormal(self):
        row = copy.deepcopy(self.rows[0])
        row["reference"] = [-3.] * 10
        for edge in row["pairs"]:
            edge[2:4] = [-1., -1.]
        self.assertEqual(a.endpoint(row)["top"], list(range(10)))
        row["pairs"][0][2:4] = [-5e-324, 0.]
        self.assertEqual(a.endpoint(row)["top"], [1])

    def test_joint_direction_and_restarts(self):
        x = a.endpoint(self.rows[0])
        y = dict(x, top=[2, 3])
        r = a.compare([[x], [y], [y], [x]])
        self.assertEqual(r["stable_switch"], 1)
        self.assertEqual(r["ties"], [0, 1, 1, 0])
        self.assertEqual(r["contrasts"]["0:3"]["top"], 0)
        self.assertEqual(a.compare([[x], [y], [x], [y]])["stable_switch"], 0)

    def test_setting_order_and_coverage(self):
        self.assertEqual(a.PLAN, ("default", "1", "1", "default"))
        mock = dict(schema=a.SCHEMA, cpu=dict(model="test", flags=[]), lane=1, runs=[])
        with self.assertRaises(ValueError):
            a.verify(mock, [])
        mock["runs"] = [dict(precision="1", plan={}, records=[], probe={})]
        with self.assertRaisesRegex(ValueError, "setting"):
            a.verify(mock, [])

    def test_worker_calls(self):
        stamp = self.plan["tokens"][0]
        decode = lambda ids, save: (ids, save)
        tokens = {"prompt": [0, 1], "common": [2]}
        calls = []

        def fake(call, args, meta, prefix, *, adjacent):
            calls.append((prefix, adjacent))
            return dict(self.rows[0], meta=meta)
        with (patch("veritas.pair_run.setup", return_value=({}, "", None, decode)) as setup,
              patch("veritas.pair_run.decode_pairs", side_effect=fake),
              patch.object(a, "validate_plan"), patch.object(a.int8_control, "probe"),
              patch.object(a, "inputs", return_value=[(stamp, tokens)]),
              patch.object(a, "perf_counter_ns", side_effect=[0, 1000000])):
            a.worker(None, None, 2)
            setup.assert_called_once_with("qwen", None, precision=True)
        self.assertEqual(calls, [(([0, 1, 2], True), True)])
