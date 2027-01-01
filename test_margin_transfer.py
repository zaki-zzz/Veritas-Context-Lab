import unittest
from fractions import Fraction
from pathlib import Path
import json
import design_gate
from veritas.margin_transfer import compare, replay, summarize
from veritas.row_exchanges import layout


def table(base, changes=None):
    changes = changes or {}
    return {"reference": [0] * 10,
            "pairs": [(i, j, changes.get((i, j), base[i]), changes.get((j, i), base[j]))
                      for i in range(10) for j in range(i + 1, 10)]}


class MarginTransferTest(unittest.TestCase):
    def test_reported_minimum_round(self):
        path = Path(__file__).resolve().parent / "transfer-data.js"
        text = path.read_text(encoding="utf8").strip()
        data = json.loads(text.removeprefix("const archives = ").removesuffix(";"))
        item = next(r for r in data["items"] if r["item"] == 76)
        table = {(i, j): (int(a), int(b)) for i, j, _, _, a, b in item["edges"]}
        leads = []
        for k in data["rounds"]:
            scores = {}
            for i, j in layout()[0][k]:
                scores[i], scores[j] = table[i, j]
            leads.append(scores.pop(8) - max(scores.values()))
        self.assertEqual(leads.index(min(leads)) + 1, 6)
        self.assertEqual(dict(round=leads.index(min(leads)) + 1,
                              lead=str(Fraction(min(leads), int(item["unit"])))),
                         replay("qwen", 76)["wheel_minimum"])

    def test_offline_page(self):
        root = Path(__file__).resolve().parent
        parser = design_gate.Page()
        parser.feed((root / "transfer.html").read_text(encoding="utf8"))
        parser.close()
        self.assertEqual(parser.errors, [])
        self.assertEqual(parser.policies, [sorted(map(list, design_gate.POLICY.items()))])
        self.assertEqual(parser.scripts, ["transfer-data.js", "transfer.js"])
        self.assertEqual(parser.styles, ["transfer.css"])
        styles = (root / "transfer.css").read_text(encoding="utf8")
        design = (root / "DESIGN.md").read_text(encoding="utf8")
        self.assertEqual(list(design_gate.check_styles(styles, design)), [])

    def test_disjoint_extrema(self):
        scores = [0] + [-5] * 9
        r = compare(table(scores), table(scores, {(0, 2): -3, (1, 2): -2}))
        self.assertEqual((r["separate"], r["joint"], r["later"]), ("-1", "2", "2"))

    def test_source_and_drift_minima_need_different_partners(self):
        # A's weakest source edge is AB. Its worst drift needs AC.
        s = [10] + [0] * 9
        r = compare(table(s, {(0, 1): 1}), table(s, {(0, 1): 1, (0, 2): 8}))
        self.assertEqual((r["earlier"], r["joint"], r["later"]), ("1", "-1", "1"))
        self.assertEqual(summarize([(1, r)])["joint_rejections"], 1)

    def test_new_winner_and_tie(self):
        s = table([1] + [0] * 9)
        r = compare(s, table([1, 2] + [0] * 8))
        self.assertEqual((r["first"], r["second"], r["later"], r["losses"]), (0, 1, "-1", 945))
        t = compare(s, table([1, 1] + [0] * 8))
        self.assertEqual((t["losses"], t["ties"], t["second"]), (0, 945, 0))
        summary = summarize([(1, r), (2, t), (3, compare(table([0] * 10), s))])
        self.assertEqual((summary["earlier_positive"], summary["tie_only"]), (2, 1))
        self.assertEqual(summary["missed_adjacent"], [])  # exact tie is visible already

    def test_different_units_and_cancellation(self):
        s = table([0.25] + [0] * 9)
        t = table([0.125] + [0] * 9)
        s["reference"] = t["reference"] = [2**54] * 10
        r = compare(s, t)
        self.assertEqual((r["earlier"], r["later"], r["joint"]), ("1/4", "1/8", "1/8"))

    def test_item_76(self):
        r = replay("qwen", 76)
        self.assertEqual((r["first"], r["second"], r["witness"]["winners"]), (8, 8, [9]))
        self.assertEqual((r["losses"], r["ties"]), (15, 0))
        self.assertLess(Fraction(r["later"]), 0)
        self.assertGreater(Fraction(r["with_rounds"]), 0)
        self.assertEqual(r["witness"]["lead"], r["later"])
        with self.assertRaises(ValueError):
            replay("qwen", 201)
