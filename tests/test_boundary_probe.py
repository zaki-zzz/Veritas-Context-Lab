import copy
import json
import unittest

from veritas.boundary_audit import BASE, audit, pair, replay
from veritas.boundary_probe import design, tails


class BoundaryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous = json.loads((BASE.parent/"prefill"/"pairs.json").read_bytes())
        cls.prior = {v["sha"]: v for v in cls.previous}
        cls.width = {r["sha"]: r["width"] for r in
                     json.loads((BASE.parent/"width"/"pairs.json").read_bytes())}
        cls.rows = list(map(json.loads, (BASE/"q-5.jsonl").read_bytes().splitlines()))

    def test_shape_and_prefix(self):
        v = tails(list(range(246)))
        for a in v.values():
            self.assertEqual(len(a), 246)
            self.assertEqual(a[:230], list(range(230)))
        self.assertEqual(v["copy"][230:], list(range(100, 116)))
        self.assertEqual(v["reverse"][230:], list(range(245, 229, -1)))
        self.assertRaises(ValueError, tails, list(range(245)))
        self.assertRaises(ValueError, tails, [1]*246)

    def test_cuts(self):
        order = list(design(self.prior))
        self.assertEqual(sum(x[2] for x in order), 12)
        self.assertTrue(all(sorted(x[1]) == [230, 244, 245, 246] for x in order))
        self.assertEqual(order, list(design(reversed(list(self.prior)))))
        result = audit("q-5", self.rows, self.prior)
        self.assertEqual([result[k]["changed"] for k in ("245", "244", "230")], [20, 30, 44])
        self.assertEqual(result["earlier_score"]["same_score_flip"], 12)

    def test_bad_margins_and_ids(self):
        p = dict(base=220, pick=1, delta=1.0, margin=2.0, changed=True)
        self.assertEqual(pair(p), (220, 2.0))
        for invalid in [dict(delta=0.9), dict(margin=float("inf")), dict(delta=float("nan")),
                        dict(pick=220), dict(base=-1), dict(changed=1), dict(base=True)]:
            self.assertRaises(ValueError, pair, dict(p, **invalid))

    def test_tampering(self):
        for change in [dict(order=[245]), dict(prompt="duplicate"), dict(threads=1),
                       dict(repeat=None, attempt="bad"), dict(model="wrong")]:
            rows = copy.deepcopy(self.rows)
            rows[0].update(change)
            self.assertRaises(ValueError, audit, "q-5", rows, self.prior)
        self.assertRaises(ValueError, audit, "q-5", self.rows[:-1], self.prior)
        prior = copy.deepcopy(self.prior)
        prior[self.rows[0]["prompt"]]["common_prefix"] = 0 if prior[self.rows[0]["prompt"]]["common_prefix"] else 1
        self.assertRaises(ValueError, audit, "q-5", self.rows, prior)

    def test_score_flip_detection(self):
        data, stats = replay(self.previous, self.width, {r["prompt"]: r for r in self.rows})
        self.assertEqual(len(data), 120)
        self.assertEqual(stats["flips_after_initial_space"], 11)
        for n, flagged, flips in [(1,20,1),(8,49,7),(12,65,12),(14,74,13),(32,77,13)]:
            self.assertEqual(stats["by_step"][str(n)], dict(flagged=flagged,score_flips=flips))
