"""Regression examples for aligned versus marginal top-set counts."""
from collections import Counter
from itertools import combinations
from unittest import TestCase

from veritas import layout_agreement as la


def independent(plans, left, right, fields):
    # Match equal categories within each group. Do not drop agreement rows.
    def counts(values):
        return Counter((tuple(s[i] for i in fields), v)
                       for s, v in zip(plans, values, strict=True))
    return len(plans) - sum((counts(left) & counts(right)).values())


class Bounds(TestCase):
    def test_opposite_changes_cancel_in_totals(self):
        plans = [(0, 1), (1, 0)]
        row = la.compare(plans, iter("AB"), iter("BA"))
        self.assertEqual((row["marginal"], row["aligned"], row["minimum"]), (0, 2, ["A", "B"]))

    def test_tie_is_a_set(self):
        out = la.compare([(0, 1), (1, 0)], ["AB", "B"], ["A", "B"])
        self.assertEqual((out["marginal"], out["aligned"], out["minimum"]), (1, 1, [""]))

    def test_identical(self):
        r = la.compare([(0,)], ["A"], ["A"])
        self.assertEqual((r["hidden"], r["minimum"], r["groups"]), (0, [""], []))

    def test_unmatched_rows(self):
        with self.assertRaises(ValueError):
            la.compare([(0,)], ["A"], [])
        with self.assertRaises(ValueError):
            la.compare([], [], [])

    def test_all_and_only_minimum_keys(self):
        plans = la.layouts()[:100]
        left = ["AB" if i % 3 else "C" for i in range(len(plans))]
        right = left[::-1]
        right[0], right[1] = right[1], right[0]
        r = la.compare(plans, left, right)
        d = sum(a != b for a, b in zip(left, right))
        self.assertGreater(d, 0)
        for n in range(11):
            keys = [la.letters(f) for f in combinations(range(10), n)
                    if independent(plans, left, right, f) == d]
            if keys:
                break
        self.assertEqual(r["minimum"], keys)


class FixedCases(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = la.replay()

    def test_no_cherry_picking(self):
        self.assertEqual(set(self.data), {"1", "2"})
        for rows in self.data.values():
            self.assertEqual(set(rows), {"270", "271", "272", "415", "416", "417"})
            for r in rows.values():
                self.assertEqual(r["layouts"], 9496)
                self.assertEqual(sum(g["count"] for g in r["groups"]), r["aligned"])
                self.assertEqual(r["marginal"], 9496 - sum((Counter(r["left"]) & Counter(r["right"])).values()))
        self.assertTrue(all(r["aligned"] == r["marginal"] == 9496
                            for r in self.data["1"].values()))

    def test_only_b_recovers_all_changes(self):
        r = self.data["2"]["415"]
        self.assertEqual((r["marginal"], r["aligned"], r["hidden"]), (160, 2144, 1984))
        self.assertEqual(r["minimum"], ["B"])
        self.assertEqual(r["left"], {"A": 1152, "B": 8344})
        self.assertEqual(r["right"], {"A": 992, "B": 8504})
        self.assertEqual({g["partner"]: g["count"] for g in r["groups"]},
                         {"A": 764, "C": 536, "D": 308, "E": 308, "I": 76, "J": 152})

    def test_two_fields_required(self):
        r = self.data["2"]["272"]
        self.assertEqual(r["minimum"], ["AD", "AE", "DJ", "EJ"])
        self.assertEqual((r["marginal"], r["aligned"]), (5754, 5846))
