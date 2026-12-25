from copy import deepcopy
import unittest

from veritas.window_audit import BASE, audit, read_rows, verify


class WindowAuditTests(unittest.TestCase):
    def setUp(self):
        self.rows = read_rows(BASE/"window.jsonl")

    def test_observations(self):
        report = verify()
        self.assertEqual(report["original"]["n"], 120)
        self.assertEqual(report["control"]["n"], 240)
        self.assertEqual(report["original"], report["full"])
        self.assertEqual(report["control"]["nonzero"], 0)
        self.assertEqual(report["both_top_changes"], 5)

    def test_missing_and_reordered(self):
        with self.assertRaises(ValueError):
            audit(self.rows[:-1])
        with self.assertRaises(ValueError):
            audit(self.rows[::-1])

    def test_invalid_measurements(self):
        for key, value in (("margin", float("nan")), ("delta", -1.0), ("base", 49152)):
            rows = deepcopy(self.rows)
            rows[0]["prefix"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                audit(rows)

    def test_broken_control(self):
        self.rows[0]["full"]["delta"] += 1
        with self.assertRaisesRegex(ValueError, "inconsistent full-window"):
            audit(self.rows)

    def test_tampered_baseline(self):
        self.rows[0]["shift"]["margin"] += .1
        with self.assertRaises(ValueError):
            audit(self.rows)
