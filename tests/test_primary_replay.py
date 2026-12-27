"""Checks for the frozen primary report, with no access to labels."""
from copy import deepcopy
import unittest

from veritas.primary_replay import BASE, read, verify_results, without_keys


class PrimaryReplayTests(unittest.TestCase):
    def setUp(self):
        self.raw = read((BASE / "primary-summary.json").read_bytes())
        self.offline = without_keys(self.raw)

    def test_offline_scope(self):
        self.assertEqual(verify_results(self.raw, self.offline, False), self.offline)
        self.assertIn("correct", self.raw["qwen"]["policies"]["guard"])
        self.assertNotIn("correct", self.offline["qwen"]["policies"]["guard"])
        with self.assertRaises(ValueError):
            verify_results(self.raw, self.offline, True)

    def test_restart_wrong_digest_and_partial(self):
        for field, value in (("archive_sha256", "b"*64), ("items", 999), ("calls", 56999)):
            obj = deepcopy(self.raw)
            obj["fp"][field] = value
            with self.assertRaises(ValueError):
                without_keys(obj)
        with self.assertRaises(ValueError):
            without_keys(dict(self.raw, run="restart-1"))

    def test_answer_conservation_and_source_only_difference(self):
        changed = deepcopy(self.raw)
        policy = changed["qwen"]["policies"]["guard"]
        policy["gained"] += 1
        with self.assertRaises(ValueError):
            without_keys(changed)
        policy["lost"] += 1
        self.assertEqual(without_keys(changed), self.offline)
        with self.assertRaises(ValueError):
            verify_results(self.raw, changed, True)

    def test_bad_counts_and_intervals(self):
        for key in ("missed_by_wheel", "strict_losses", "miss_ci_ppm"):
            obj = deepcopy(self.offline)
            obj["qwen"][key] = -1
            with self.assertRaises(ValueError):
                verify_results(self.raw, obj, False)
