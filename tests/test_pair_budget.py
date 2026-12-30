"""Public replay and exhaustive checks for the adjacent-pair disruption budget."""
import unittest
from fractions import Fraction
from itertools import combinations
from random import Random

from veritas.pair_budget import analyze, rows


LABELS = tuple(range(10))
EDGES = tuple(combinations(LABELS, 2))
ORIGINAL = frozenset(zip(LABELS[::2], LABELS[1::2]))


def layouts(labels):
    if not labels:
        yield ()
        return
    for j in range(1, len(labels)):
        for tail in layouts(labels[1:j] + labels[j + 1:]):
            yield ((labels[0], labels[j]),) + tail


class PairBudgetTests(unittest.TestCase):
    def test_item_79_requires_four_replacements(self):
        row = next(rows("qwen", 79))
        self.assertEqual((row["target"], row["first_loss"], row["worst_cost"]), (1, 4, 4))
        self.assertTrue(row["wheel_miss"])
        leads = [Fraction(w["margin"]) for w in row["witnesses"]]
        self.assertTrue(all(v > 0 for v in leads[:3]))
        self.assertLess(leads[3], 0)

    def test_item_6_loss_precedes_worst_margin(self):
        row = next(rows("qwen", 6))
        self.assertEqual((row["target"], row["first_loss"], row["worst_cost"]), (1, 3, 4))
        self.assertTrue(row["wheel_miss"])
        _, two, three, four = [Fraction(w["margin"]) for w in row["witnesses"]]
        self.assertTrue(four < three < 0 < two)

    def test_partner_can_beat_target_in_first_wheel_round(self):
        # The initial wheel pairs A with J. J beats A only in that pair.
        pairs = [(i, j, -1 if i == 0 else -2, 0 if (i, j) == (0, 9) else -2)
                 for i, j in EDGES]
        result = analyze([0] * 10, pairs)
        self.assertEqual((result["first_loss"], result["worst_cost"]), (2, 2))
        self.assertFalse(result["wheel_miss"])
        self.assertEqual(result["witnesses"][1]["rival"], 9)

    def test_tied_winners_use_earliest_label_and_minimum_cost(self):
        result = analyze([0] * 10, [(i, j, -1, -1) for i, j in EDGES])
        self.assertEqual(result["target"], 0)
        self.assertIsNone(result["first_loss"])
        self.assertFalse(result["wheel_miss"])
        self.assertEqual(result["worst_cost"], 0)
        for w in result["witnesses"]:
            self.assertEqual((w["margin"], w["changed"]), ("0", 0))
            self.assertEqual(set(w["pairs"]), ORIGINAL)

    def test_sub_ulp_reference_difference_is_not_a_tie(self):
        tiny = 2.0 ** -60
        result = analyze([-tiny, 0] + [-2] * 8, [(i, j, -1, -1) for i, j in EDGES])
        self.assertEqual(result["target"], 1)
        self.assertIsNone(result["first_loss"])
        for w in result["witnesses"]:
            self.assertEqual(Fraction(w["margin"]), Fraction(tiny))

    def test_invalid_edges_and_nonfinite_inputs(self):
        edges = [(i, j, 0, 0) for i, j in EDGES]
        for bad in (edges[:-1], [edges[1]] + edges[1:], [(1, 0, 0, 0)] + edges[1:],
                    [(0, 1, 0, float("inf"))] + edges[1:]):
            with self.assertRaises(ValueError):
                analyze([0] * 10, bad)
        with self.assertRaises(ValueError):
            analyze([float("nan")] * 10, edges)

    def test_budget_minima_and_witnesses_against_every_layout(self):
        all_layouts = tuple(layouts(LABELS))
        self.assertEqual(len(set(all_layouts)), 945)
        rng = Random(20261231)
        values = [0, -1, -1, -2, -(2.0 ** -60), -0.1]
        for trial in range(24):
            ref = [rng.choice(values) for _ in LABELS]
            pairs = [(i, j, rng.choice(values), rng.choice(values)) for i, j in EDGES]
            rng.shuffle(pairs)
            with self.subTest(trial=trial):
                self.compare_with_enumeration(ref, pairs, all_layouts)

    def compare_with_enumeration(self, ref, pairs, all_layouts):
        table = {(i, j): (Fraction(ref[i]) + Fraction(x), Fraction(ref[j]) + Fraction(y))
                 for i, j, x, y in pairs}

        def scores(layout):
            totals = [None] * 10
            for i, j in layout:
                totals[i], totals[j] = table[i, j]
            return totals

        initial = scores(ORIGINAL)
        target = initial.index(max(initial))
        rivals = set(LABELS) - {target}
        outcomes = []
        for m in all_layouts:
            s = scores(m)
            outcomes.append((s[target] - max(s[i] for i in rivals), len(ORIGINAL.difference(m))))
        result = analyze(ref, pairs)
        self.assertEqual(result["target"], target)
        self.assertEqual(result["worst_cost"], min(outcomes)[1])
        self.assertEqual(result["first_loss"], min((c for g, c in outcomes if g < 0), default=None))
        self.assertEqual([w["budget"] for w in result["witnesses"]], [0, 2, 3, 4])
        for w in result["witnesses"]:
            expected = min((g, c) for g, c in outcomes if c <= w["budget"])
            self.assertEqual((Fraction(w["margin"]), w["changed"]), expected)
            m = tuple(sorted(w["pairs"]))
            self.assertIn(m, all_layouts)
            s = scores(m)
            self.assertIn(w["rival"], rivals)
            self.assertEqual(s[w["rival"]], max(s[i] for i in rivals))
            self.assertEqual((s[target] - s[w["rival"]], len(ORIGINAL.difference(m))), expected)
        last = result["witnesses"][-1]
        self.assertEqual((Fraction(last["margin"]), last["changed"]), min(outcomes))


class RowConstraintTests(unittest.TestCase):
    def test_interleaved_rows_can_need_three_switches(self):
        # Labels 1,2,4,6 must remain in row zero and each pair is increasing.
        reference = frozenset(((1, 3), (2, 5), (4, 7), (6, 8)))
        permitted = [frozenset(m) for m in layouts(tuple(range(1, 9)))
                     if {i for i, j in m} == {1, 2, 4, 6}]
        (goal,) = [m for m in permitted if (1, 8) in m]
        reached = {reference}
        for _ in range(2):
            reached = {m for m in permitted if any(len(m - p) <= 2 for p in reached)}
        self.assertNotIn(goal, reached)
        self.assertTrue(any(len(goal - p) == 2 for p in reached))


if __name__ == "__main__":
    unittest.main()
