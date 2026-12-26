import unittest
import copy
from fractions import Fraction as F
from itertools import combinations

from veritas.words import TABLES, inputs
from veritas.words_audit import EPS, assess, check_linux, crossing, load, report, scores, top, validate


class WordGrid(unittest.TestCase):
    def test_balance(self):
        rows = inputs()
        self.assertEqual(len(rows), 80)
        for key in TABLES:
            block = [a for a in rows if a["domain"] == key]
            for offset in (0, 1):
                self.assertEqual(sorted(a["correct"] for a in block[offset::2]), list(range(10)))
            for left, right in zip(block[::2], block[1::2]):
                self.assertEqual(left["prompt"].split("Question:")[0], right["prompt"].split("Question:")[0])
                for a in (left, right):
                    self.assertIn(a["person"] + ": " + a["choices"][a["correct"]] + "\n", a["prompt"])

    def test_tie_and_strict_threshold(self):
        tail = list(map(F, range(-2, -10, -1)))
        a = [F(0), -EPS] + tail
        b = [-2 * EPS, F(0)] + tail
        diff = assess(a, b, 1)
        self.assertEqual(diff["swaps"], [[0, 1]])
        self.assertTrue(diff["gained"])
        self.assertFalse(diff["robust"] or diff["clear"] or diff["safe"])
        tied = assess(a, [F(0), F(0)] + tail, 0)
        self.assertTrue(tied["changed"] and tied["lost"])
        self.assertEqual(tied["ties"], [0, 1])
        self.assertFalse(tied["swaps"] or tied["safe"])
        same = assess(b, [v + 1000 for v in b], 1)
        self.assertTrue(same["safe"])
        self.assertEqual(same["span"], 0)

    def test_first_contact(self):
        def probe(a, b):
            return crossing(a + [0] * 7, b + [0] * 7)
        self.assertEqual(probe([5, 5, 2], [5, 4, 2])["ratio"], "0+")
        self.assertEqual(probe([5, 5, 2], [5, 5, 5])["ratio"], "1")
        self.assertEqual(probe([5, 3, 1], [5, 5, 1])["ratio"], "1")
        self.assertEqual(probe([5, 4, 3], [5, 4, 7])["ratio"], "1/2")
        self.assertEqual(crossing([0, -1, -2], [1, 0, -4])["state"], "stable")
        hit = crossing([0, -1, -2], [0, -1, 2])
        self.assertEqual(hit["ratio"], "1/2")
        self.assertEqual(hit["challengers"], [2])
        self.assertTrue(hit["missed"])
        hit = crossing([0, -1, -2], [0, 0, 0])
        self.assertEqual(hit["ratio"], "1")
        self.assertEqual(hit["challengers"], [1, 2])
        self.assertFalse(hit["missed"])
        hit = crossing([0, -1, -2], [0, 1, 4])
        self.assertEqual(hit["ratio"], "1/3")
        self.assertTrue(hit["later"])
        self.assertFalse(hit["missed"])

    def test_bad_records(self):
        row = inputs()[0]
        record = load(None, "smol")[0]
        validate(record, "smol", 1, row)
        for keys, value, error in [
            (("meta", "index"), 2, "input"),
            (("after",), "0" * 64, "mutation"),
            (("reference", 0), float("nan"), "probabilities"),
            (("reference", 0), 0.0, "mass"),
            (("options", "0", "cached"), 0.1, "probabilities"),
            (("options", "0", "full", "logp", 0), float("-inf"), "probabilities"),
        ]:
            bad = copy.deepcopy(record)
            ptr = bad
            for k in keys[:-1]:
                ptr = ptr[k]
            ptr[keys[-1]] = value
            with self.assertRaisesRegex(ValueError, error):
                validate(bad, "smol", 1, row)

    def test_fixed_word_term(self):
        record = load(None, "smol")[5]
        points = scores(record)
        self.assertEqual(top(points["R"]), [1])
        self.assertEqual(top(points["K"]), [0])
        for i, p in enumerate(points["P"]):
            opt = record["options"][str(i)]
            self.assertEqual(points["R"][i] - p, F(opt["full"]["logp"][-1]))
            self.assertEqual(points["K"][i] - p, F(opt["cached"]))

    def test_ubuntu_comparison(self):
        smol, _ = report(load(None, "smol"), "smol")
        check_linux(smol)
        with self.assertRaisesRegex(ValueError, "Ubuntu digest"):
            check_linux(dict(smol, sha256="0" * 64))
        smol["all"]["pairs"]["RK"]["indices"].pop()
        with self.assertRaisesRegex(ValueError, "Ubuntu indices"):
            check_linux(smol)

    def test_integer_cross_check(self):
        # Every binary64 denominator divides the largest one here.
        for model in ("smol", "qwen", "fp"):
            for record in load(None, model):
                groups = [record["reference"],
                          [record["options"][str(i)]["full"]["logp"][-1] for i in range(10)],
                          [record["options"][str(i)]["cached"] for i in range(10)]]
                scale = max(x.as_integer_ratio()[1] for g in groups for x in g)
                def units(x):
                    n, d = x.as_integer_ratio()
                    return n * (scale // d)
                a, b = [[units(p) + units(x) for p, x in zip(groups[0], g)] for g in groups[1:]]
                s = scores(record)
                for v, key in [(a, "R"), (b, "K")]:
                    self.assertEqual([i for i, x in enumerate(v) if x == max(v)], top(s[key]))
                swaps = [[i,j] for i,j in combinations(range(10), 2)
                         if a[i] < a[j] and b[i] > b[j] or a[i] > a[j] and b[i] < b[j]]
                self.assertEqual(assess(s["R"], s["K"], 0)["swaps"], swaps)
