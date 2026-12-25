import unittest

from veritas.holdout_audit import BASE, read, verify, summarize, tally


class FreshTests(unittest.TestCase):
    def setUp(self):
        self.rows = read(BASE/"pairs.json")

    def test_fixed_grid(self):
        stats = verify()
        self.assertEqual(stats["total"]["n"], 120)
        self.assertEqual(len(stats["by_seed"]), 20)
        endpoints = stats["total"]["alerts"]
        self.assertEqual(len(stats["missed"]), endpoints["14"]["missed"])
        self.assertEqual(endpoints["32"]["missed"], 0)
        self.assertEqual([endpoints[str(k)]["caught"] for k in (1, 8, 12, 14, 32)],
                         sorted(v["caught"] for v in endpoints.values()))

    def test_inclusive_cutoff(self):
        def row(n, flip=True):
            return {"step": n, "full": {"exact": True}, "split": {"exact": not flip}}
        data = tally([row(14), row(15), row(0, False), row(1, False)])
        self.assertEqual(data["alerts"]["14"], dict(flagged=2, caught=1, missed=1, other=1))
        self.assertEqual(tally([row(0, False)])["flips"], 0)

    def test_prior_digest(self):
        self.rows[0]["sha"] = read(BASE.parent/"width"/"pairs.json")[0]["sha"]
        with self.assertRaisesRegex(ValueError, "digest"):
            summarize(self.rows)

    def test_order_and_size(self):
        with self.assertRaisesRegex(ValueError, "incomplete"):
            summarize(self.rows[:-1])
        with self.assertRaisesRegex(ValueError, "order"):
            summarize(self.rows[::-1])

    def test_alert_changed(self):
        self.rows[0]["step"] += 1
        with self.assertRaisesRegex(ValueError, "difference"):
            summarize(self.rows)

    def test_stop_changed(self):
        arm = self.rows[0]["full"]
        arm["budget"] = not arm["budget"]
        with self.assertRaisesRegex(ValueError, "stop"):
            summarize(self.rows)
