"""Validate the display projections and key contrasts offline."""
from design_gate import check_styles
import unittest

from veritas import split_archive as stored


class OrderReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = stored.replay()

    def test_exposure(self):
        self.assertEqual(len(self.data["example"]), 64)
        self.assertEqual(len(self.data["first_A"]), 3)
        totals = 0
        for index, expected in (("1", "ABBA"), ("2", "BAAB"), ("3", "ABBA")):
            job = self.data["jobs"][index]
            self.assertEqual(job["order"], expected)
            self.assertEqual(job["calls"], 2520)
            self.assertEqual([(c["a"], c["b"], c["kind"]) for c in job["contrasts"]],
                             [(0, 1, "order"), (3, 2, "order"), (0, 3, "repeat"), (1, 2, "repeat")])
            self.assertEqual(len(job["slots"]), 4)
            for slot in job["slots"]:
                self.assertEqual(sorted(r["index"] for r in slot["rows"]),
                                 [270, 271, 272, 415, 416, 417])
                totals += len(slot["rows"])
        self.assertEqual(totals, 72)

    def test_correct_archive_and_live_distinction(self):
        old = stored.live.historical()[1]
        self.assertTrue(stored.example(old[271])["hidden"])
        self.assertTrue(stored.example(old[416])["hidden"])
        self.assertFalse(stored.example(old[270])["hidden"])
        with self.assertRaisesRegex(ValueError, "both executions"):
            stored.example(old[271], [])


    def test_display_styles_and_first_a_scores(self):
        base = stored.BASE.parent
        doc = (base / "split.html").read_text(encoding="utf8")
        css = doc.split("<style>")[1].split("</style>")[0]
        self.assertEqual(list(check_styles(css, (base/"DESIGN.md").read_text(encoding="utf8"))), [])
        cross = self.data["first_A"]
        self.assertEqual([c["table"]["logp"] for c in cross], [0, 2, 2])
        for c in cross:
            self.assertEqual(c["table"]["logits"], 0)
            self.assertEqual(c["table"]["winners"], 0)
