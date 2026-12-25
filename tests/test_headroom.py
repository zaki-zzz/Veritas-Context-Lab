import copy
import unittest

from veritas.headroom import schedule
from veritas.headroom_audit import BASE, design_ok, read, summarize, verify


class Headroom(unittest.TestCase):
    def setUp(self):
        self.pairs = read(BASE / "pairs.json")

    def test_grid(self):
        plan = list(schedule())
        self.assertEqual(len(plan), 300)
        self.assertEqual(len({tuple(m[k] for k in ("capacity", "length", "seed", "position"))
                              for m in plan}), 300)
        self.assertEqual(len({m["block"] for m in plan}), 10)
        spec = read(BASE / "protocol.json")
        design_ok(spec)
        spec["conditions"].reverse()
        with self.assertRaises(ValueError):
            design_ok(spec)

    def test_denominators(self):
        counts = verify()["total"]
        self.assertEqual(counts["pairs"], 150)
        self.assertEqual(counts["small_exact"], counts["small_only"]+counts["both"])
        self.assertEqual(counts["large_exact"], counts["large_only"]+counts["both"])
        self.assertEqual(counts["pairs"], sum(counts[k] for k in
                         ("neither", "both", "small_only", "large_only")))
        self.assertGreater(counts["flagged_exact"], 0)
        self.assertTrue(all(c["pairs"] == 15 for c in verify()["by_gap"].values()))

    def test_reject_invalid(self):
        for field, value in [("position", 18), ("common_prefix", 40), ("answer", "private"),
                             ("gap", True), ("sha", self.pairs[1]["sha"])]:
            with self.assertRaises(ValueError):
                summarize([{**self.pairs[0], field: value}, *self.pairs[1:]])
        for field, value in [("flag", 1), ("predicted", 2), ("evaluated", 511.0),
                             ("cache_n", 1), ("token_ids", [3]), ("stop", "invalid")]:
            broken = copy.deepcopy(self.pairs)
            self.assertEqual(broken[0]["gap"], 1)
            broken[0]["small"][field] = value
            with self.assertRaises(ValueError):
                summarize(broken)
        for broken in (self.pairs[:-1], self.pairs + self.pairs[:1]):
            with self.assertRaises(ValueError):
                summarize(broken)
