"""Exhaustive row-control oracle over synthetic, fixed-orientation tables."""
from fractions import Fraction
from itertools import combinations, permutations, product
from random import Random
import unittest

from veritas.row_exchanges import analyze, one


LABELS = range(10)
AE = tuple(range(5))


def row_groups():
    # Pick the first row, then try every ordering of its complementary row.
    for first in combinations(LABELS, 5):
        group = []
        other = sorted(set(LABELS) - set(first))
        for second in permutations(other):
            if all(i < j for i, j in zip(first, second)):
                partners = [None] * 10
                for i, j in zip(first, second):
                    partners[i] = j
                    partners[j] = i
                group.append(tuple(partners))
        if group:
            yield first, group


GROUPS = dict(row_groups())


def oracle(reference, pairs):
    scores = {}
    for i, j, x, y in pairs:
        scores[i, j] = Fraction(reference[i]) + Fraction(x)
        scores[j, i] = Fraction(reference[j]) + Fraction(y)
    t = max(LABELS, key=lambda i: scores[i, i ^ 1])
    result = dict(leader=t, loss=False, within=False, exchange=False, top_tie=False,
                  leader_fixed=False, adjacent_fixed=False, challenger_fixed=False,
                  ae_first=False)
    for first, group in GROUPS.items():
        wins, losses = [], []
        for partners in group:
            points = [scores[i, partners[i]] for i in LABELS]
            best = max(points)
            top = [i for i in LABELS if points[i] == best]
            result["top_tie"] |= len(top) > 1
            if top == [t]:
                wins.append(partners)
            elif t not in top:
                losses.append((partners, top))
        result["loss"] |= bool(losses)
        # Examine all opposite-sign schedule pairs, including non-neighbors.
        for win, (lose, top) in product(wins, losses):
            result["within"] = True
            result["ae_first"] |= first == AE
            changed = {i for i in LABELS if win[i] != lose[i]}
            if len(changed) == 4:
                result["exchange"] = True
                result["leader_fixed"] |= t not in changed
                result["adjacent_fixed"] |= t not in changed and win[t] == (t ^ 1)
                result["challenger_fixed"] |= len(top) == 1 and top[0] not in changed
    return result


def table(score):
    return [(i, j, score(i, j), score(j, i)) for i, j in combinations(LABELS, 2)]


class RowExchangeTests(unittest.TestCase):
    def check(self, pairs, reference=None, **expected):
        ref = [0] * 10 if reference is None else reference
        truth = oracle(ref, pairs)
        for key, value in expected.items():
            self.assertEqual(truth[key], value, key)
        actual = analyze(ref, pairs)
        for key, value in truth.items():
            self.assertIs(type(actual[key]), type(value), key)
            self.assertEqual(actual[key], value, key)
        return truth

    def test_oracle_coverage(self):
        schedules = [p for group in GROUPS.values() for p in group]
        self.assertEqual(len(GROUPS), 42)
        self.assertEqual(len(GROUPS[AE]), 120)
        self.assertEqual(len(schedules), 945)
        self.assertEqual(len(set(schedules)), 945)

    def test_ties_are_not_strict_wins(self):
        self.check(table(lambda i, j: 0), leader=0, top_tie=True, loss=False, within=False)
        # Adjacent scores tie at the top. The leader can lose but never win strictly.
        self.check(table(lambda i, j: -1 if i == 0 and j == 9 else 0),
                   leader=0, top_tie=True, loss=True, within=False)

    def test_tied_challengers_are_not_unique(self):
        def score(i, j):
            if i == 0:
                return 1 if j == 9 else 3
            return 2 if i in (4, 5) else 0

        self.check(table(score), exchange=True, top_tie=True, challenger_fixed=False)

    def test_strict_reversal_can_require_more_than_one_exchange(self):
        # A must hold B or F to win, while C needs G to beat A. An exchange
        # changing both A and C cannot move G from a winning A to C.
        def score(i, j):
            if i == 0:
                return 3 if j in (1, 5) else 2
            if i == 2:
                return 3 if j == 6 else 2
            return 0

        self.check(table(score), within=True, ae_first=True, top_tie=True, exchange=False)

    def test_loss_can_require_a_row_change(self):
        def score(i, j):
            if i == 0:
                return 3 if j == 1 else 1
            return 2 if i == 1 else 0

        self.check(table(score), loss=True, within=False, top_tie=False)

    def test_fixed_partner_need_not_be_adjacent(self):
        def score(i, j):
            if i == 0:
                return 4
            return 7 if (i, j) == (3, 1) else 0

        self.check(table(score), leader_fixed=True, adjacent_fixed=False,
                   challenger_fixed=False, ae_first=False)

    def test_different_exchanges_can_witness_different_controls(self):
        def score(i, j):
            if i == 0:
                return 1 if j == 9 else 4
            if i == 2:
                return 7 if j == 8 else 2
            return 0

        self.check(table(score), leader_fixed=True, adjacent_fixed=True,
                   challenger_fixed=True, ae_first=True, top_tie=False)

    def test_exact_sum_survives_float_rounding(self):
        # Every naive binary64 sum here rounds to -1.0.
        pairs = table(lambda i, j: -(2.0 ** -55) if i == 7 else -(2.0 ** -54))
        self.check(pairs, [-1.0] * 10, leader=7, top_tie=False, loss=False)

    def test_seeded_tables_and_permuted_input(self):
        rng = Random(8527)
        for span in (2, 11, 500):
            with self.subTest(span=span):
                ref = [rng.uniform(-1, 1) for _ in LABELS]
                pairs = table(lambda i, j: rng.randint(-span, span))
                expected = self.check(pairs, ref)
                witnesses = analyze(ref, pairs)["witnesses"]
                rng.shuffle(pairs)
                self.check(pairs, ref, **expected)
                self.assertEqual(witnesses, analyze(ref, pairs)["witnesses"])

    def test_original_leader_pair_on_item_100(self):
        item = one("qwen", 100)
        self.assertTrue(item["fixed_miss"])
        self.assertEqual(item["leader"], 1)
        a = item["witnesses"]["adjacent_fixed"]
        self.assertEqual(a["win"]["winners"], [1])
        self.assertEqual(a["loss"]["winners"], [2])
        self.assertEqual(a["win"]["scores"][1], a["loss"]["scores"][1])
        self.assertEqual(set(a["win"]["pairs"]) & set(a["loss"]["pairs"]),
                         {(0, 1), (5, 7), (8, 9)})
        self.assertTrue(Fraction(a["win"]["lead"]) > 0 > Fraction(a["loss"]["lead"]))
        self.assertNotEqual(a, item["witnesses"]["challenger_fixed"])
        for k in (68, 331):
            exception = one("qwen", k)
            self.assertTrue(exception["loss"])
            self.assertEqual(exception["witnesses"], {})
        self.assertFalse(one("fp", 100)["loss"])
        for k in (False, 0, 1001):
            with self.assertRaises(ValueError):
                one("qwen", k)

    def test_invalid_table(self):
        pairs = table(lambda i, j: 0)
        ref = [0] * 10
        cases = [
            (ref[:-1], pairs), (ref + [0], pairs), ([float("nan")] + ref[1:], pairs),
            (["0"] + ref[1:], pairs), (ref, pairs[:-1]), (ref, pairs + pairs[:1]),
        ]
        for bad in ((0, 2, 0, 0), (1, 0, 0, 0), (0, 0, 0, 0), (-1, 1, 0, 0),
                    (0, 10, 0, 0), (0.0, 1, 0, 0), (0, 1, 0), (0, 1, 0, 0, 0),
                    (0, 1, "0", 0), (0, 1, 0, float("inf")), (0, 1, float("nan"), 0)):
            cases.append((ref, [bad] + pairs[1:]))
        for index, (reference, rows) in enumerate(cases):
            with self.subTest(case=index), self.assertRaises(ValueError):
                analyze(reference, rows)


if __name__ == "__main__":
    unittest.main()
