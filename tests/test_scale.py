import json
import unittest

from veritas.seed_audit import compute as seed_summary, folds
from veritas.scale_audit import BASE, audit, read, verify
from veritas.scale_control import inputs
from veritas.scale_probe import Window


class ScaleTest(unittest.TestCase):
    def setUp(self):
        self.rows = read(BASE/"observations.jsonl")
        self.extra = read(BASE/"controls.jsonl")
        self.config = json.loads((BASE/"setup.json").read_bytes())

    def test_export(self):
        r = verify()
        self.assertEqual(r["pooled"]["sham"]["n"], 480)
        self.assertEqual(r["extension"]["prefix"]["copy"]["n"], 108)
        self.assertEqual(r["calibration"]["original"]["same"]["n"], 12)
        self.assertEqual(r["followup"]["prefix"]["inside"]["n"], 12)

    def test_bad_join(self):
        self.rows[1], self.rows[2] = self.rows[2], self.rows[1]
        with self.assertRaisesRegex(ValueError, "stratum"):
            audit(self.config, self.rows, self.extra)

    def test_missing_pair(self):
        with self.assertRaisesRegex(ValueError, "cohort"):
            audit(self.config, self.rows, self.extra[:-1])

    def test_sham_disagreement(self):
        self.rows[0]["full"]["copy"]["delta"] += 1
        with self.assertRaisesRegex(ValueError, "unequal"):
            audit(self.config, self.rows, self.extra)

    def test_bad_control(self):
        self.extra[1]["prefix"]["inside"]["delta"] = float("nan")
        with self.assertRaisesRegex(ValueError, "magnitude"):
            audit(self.config, self.rows, self.extra)

    def test_bad_shift(self):
        self.rows[0]["shift"]["margin"] += 0.01
        with self.assertRaises(ValueError):
            audit(self.config, self.rows, self.extra)

    def test_bad_config(self):
        with self.assertRaisesRegex(ValueError, "setup"):
            audit(dict(self.config, threads=4), self.rows, self.extra)
        with self.assertRaises(ValueError):
            Window(None, 229)

    def test_followup_positions(self):
        for token in [0, 1, 229]:
            original = list(range(246))
            original[229] = token
            test = inputs(original)
            self.assertEqual(test["constant"][:230], original[:230])
            self.assertEqual(test["constant"][230:], [0]*16)
            self.assertEqual([i for i, (a, b) in enumerate(zip(original, test["inside"])) if a != b], [229])

    def test_group_holdout(self):
        r = seed_summary()
        self.assertEqual(r["total"], dict(pairs=120, caught=12, missed=1, other_alerts=61))
        self.assertEqual(r["misses"], [dict(seed=1018, width=12, position=50, step=14, cutoff=12)])
        data = json.loads((BASE.parent/"width"/"pairs.json").read_bytes())
        pairs = json.loads((BASE.parent/"prefill"/"pairs.json").read_bytes())
        self.assertEqual(r, folds(pairs, data[::-1]))
        with self.assertRaisesRegex(ValueError, "grid"):
            folds(pairs, data[1:] + data[1:2])
