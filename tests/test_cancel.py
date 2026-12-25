import json
import unittest

from veritas.cancel_audit import (
    EPS, MODELS, ROOT, analyse, build, compare, indices, load_inputs,
    ranking, unique, validate, path_diagnostics,
)


class Cancellation(unittest.TestCase):
    def test_ties_and_strict_threshold(self):
        a = [0, 0, EPS, 3*EPS] + list(range(1, 7))
        b = [2*EPS, EPS, 0, -EPS] + list(range(1, 7))
        p = compare(a, b, 0)
        self.assertEqual(p["ties"], [1, 0])
        self.assertEqual(len(p["swaps"]), 5)
        self.assertEqual(p["robust"], 2)
        self.assertFalse(p["changed"])
        self.assertEqual(ranking(a)[:2], [9, 9])

    def test_invariant_terms(self):
        scores = [3, 3, 1, 0] + list(range(-6, 0))
        p = compare(scores, [v-100 for v in scores], 1)
        self.assertEqual(p["swaps"], [])
        self.assertFalse(p["gained"] or p["lost"])
        tied = compare(scores, [4]+scores[1:], 0)
        self.assertTrue(tied["changed"] and tied["gained"])
        self.assertEqual(tied["swaps"], [])

    def test_return_to_same_winner(self):
        # Dropping one target gives 1 the lead, dropping the second restores 0.
        p = [[0, -2]+[0]*11, [-2, 0]+[0]*9+[-1, 0]] + [[-10]*13]*8
        d = path_diagnostics(p, [0]*10)
        self.assertEqual(d["tops"][:3], [[0], [1], [0]])
        self.assertTrue(d["hidden"])
        self.assertEqual(d["steps"], 2)
        # The bound only certifies the two endpoints.
        self.assertFalse(d["certified"])
        p = [[0]*11+[-i, 0] for i in range(10)]
        self.assertTrue(path_diagnostics(p, [0]*10)["certified"])

    def test_duplicate_json(self):
        with self.assertRaises(ValueError):
            json.loads('{"6":1,"6":2}', object_pairs_hook=unique)

    def test_corruption(self):
        inputs = load_inputs()
        raw = (ROOT/"qwen.jsonl").read_bytes().splitlines()[0]
        for path, value in [
            (["meta", "digits", 0], 16),
            (["meta", "index"], True),
            (["reference", 2], 1.0),
            (["options", "0", "sham"], "GG"*32),
            (["options", "0", "full", "logp", 0], float("nan")),
            (["options", "0", "full", "logp"], [-0.1]*12),
        ]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                r = obj = json.loads(raw)
                for key in path[:-1]:
                    obj = obj[key]
                obj[path[-1]] = value
                validate(r, "qwen", 1, inputs[0])

    def test_first_example(self):
        r = json.loads((ROOT/"qwen.jsonl").read_bytes().splitlines()[0])
        d = analyse(r)
        self.assertEqual(d["truth"], 6)
        self.assertEqual(d["full"]["ranks"]["J"].index(1), 4)
        self.assertEqual(d["full"]["ranks"]["S"].index(1), 6)
        self.assertIn([4, 6], d["full"]["pairs"]["JS"]["swaps"])
        self.assertEqual(d["limited"]["shared"], 1)
        self.assertEqual(d["limited"]["digit"], 1)
        r["options"]["0"]["sham"] = "0"*64
        self.assertEqual(analyse(r)["sham_mismatch"], [0])

    def test_rebuild(self):
        summaries = build()
        expected = {"qwen": (48, 263, 4), "smol": (55, 398, 1), "fp": (0, 0, 0)}
        for m in MODELS:
            counts = summaries[m]["full"]["all"]["pairs"]["JS"]
            self.assertEqual(tuple(counts[k] for k in ("prompts", "swaps", "changed")), expected[m])
            if m != "fp":
                limited = summaries[m]["limited"]["all"]
                self.assertEqual(limited["pairs"]["JS"]["swaps"], 0)
                self.assertEqual(limited["varying_digit"], 0)
                self.assertEqual(limited["varying_shared"], 0)
                self.assertEqual(summaries[m]["sham_mismatches"], 0)
            self.assertEqual(summaries[m]["sham_passes"], 0 if m == "fp" else 40)
            report = summaries[m]["full"]["all"]
            self.assertEqual(report["prompts"], len(indices(m)))
            for score in report["scores"].values():
                self.assertEqual(sum(score["gold_histogram"]), report["prompts"])

    def test_matched_extension(self):
        from veritas.cancel_extension import build as extend, NEW
        self.assertEqual(NEW, tuple(range(3, 67)))
        stats = extend()
        self.assertEqual(stats["additional"]["full"]["all"]["prompts"], 64)
        for key in ("swaps", "changed"):
            cells = stats["paired"][key]
            self.assertEqual(sorted(i for ids in cells.values() for i in ids), list(range(1, 69)))
            reference = stats["combined"]["full"]["all"]["pairs"]["JS"]
            self.assertEqual(len(cells["fp_only"])+len(cells["both"]),
                             reference["prompts" if key=="swaps" else "changed"])

    def test_pairing_detects_position_mismatch(self):
        from veritas.cancel_extension import paired
        x = dict(seed=4101, index=1, expected="AA3278879876", position=0)
        with self.assertRaisesRegex(ValueError, "unpaired"):
            paired([x], [dict(x, position=50)])
