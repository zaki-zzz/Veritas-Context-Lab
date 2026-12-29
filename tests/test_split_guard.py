"""Mixed partitions, ties, exact input semantics, witnesses and target selection."""
from fractions import Fraction
from itertools import combinations
import random
import unittest

from veritas.split_guard import by_pairs, one


def partitions(vertices):
    if not vertices:
        yield ()
        return
    for partner in vertices:
        head = tuple(sorted({vertices[0], partner}))
        for tail in partitions([v for v in vertices if v not in head]):
            yield (head,) + tail


class MixedTests(unittest.TestCase):
    def test_all_targets(self):
        rng = random.Random(290102)
        for n in (2, 4, 6, 8):
            for repeat in range(5):
                pool = [-0.1, -1.0, -1.0, 0, -2**-72, -2]
                ref = rng.choices(pool, k=n)
                solo = rng.choices(pool, k=n)
                edges = [[i, j, *rng.choices(pool, k=2)] for i, j in combinations(range(n), 2)]
                blocks = {(i,): (Fraction(solo[i]) + Fraction(ref[i]),) for i in range(n)}
                for i, j, a, b in edges:
                    blocks[i, j] = Fraction(ref[i]) + Fraction(a), Fraction(ref[j]) + Fraction(b)

                def values(schedule):
                    return {i: v for b in schedule for i, v in zip(b, blocks[b], strict=True)}

                levels = [[] for _ in range(n//2 + 1)]
                for schedule in partitions(list(range(n))):
                    levels[n-len(schedule)].append(values(schedule))
                for t in range(n):
                    with self.subTest(n=n, repeat=repeat, t=t):
                        result = by_pairs(ref, solo, edges, t)
                        self.assertEqual(result, by_pairs(ref, solo, edges[::-1], t))
                        target, rows = result
                        self.assertEqual(t, target)
                        for p, (entry, level) in enumerate(zip(rows, levels, strict=True)):
                            expected = min(s[t] - max(s[i] for i in s if i != t) for s in level)
                            self.assertEqual(entry["lead"], expected)
                            witness = entry["schedule"]
                            self.assertEqual(n - len(witness), p)
                            self.assertEqual(sorted(sum(witness, ())), list(range(n)))
                            self.assertNotEqual(entry["rival"], t)
                            actual = values(witness)
                            self.assertEqual(actual[t] - actual[entry["rival"]], expected)

    def test_ties_and_a_sub_ulp_crossing(self):
        ref = [-1] * 6
        edges = [[i, j, 0, 0] for i, j in combinations(range(6), 2)]
        target, rows = by_pairs(ref, [0]*6, edges)
        self.assertEqual(target, 0)
        self.assertEqual([row["lead"] for row in rows], [0]*4)
        # A always beats B in pure layouts. Pair AC produces a lower A.
        delta = 2**-70
        solo = [0, -delta, -1, -1, -1, -1]
        for edge in edges:
            edge[2:] = [-2*delta if edge[:2] == [0, 2] else (0 if edge[0] == 0 else -1), -1]
        t, rows = by_pairs(ref, solo, edges)
        self.assertEqual(t, 0)
        self.assertEqual([r["lead"] < 0 for r in rows], [False, True, True, False])
        self.assertEqual(rows[2]["lead"], -Fraction(delta))

    def test_malformed(self):
        rows = [[0, 1, -2, -1]]
        for ref, solo, edges, target in [
            ([], [], [], None), ([0]*3, [0]*3, [], None), ([0, 0], [0], rows, None),
            ([0, 0], [0, 0], [[1, 0, 0, 0]], None),
            ([0, 0], [0, 0], rows, True), ([0, 0], [0, 0], rows, 2),
            ([0]*4, [0]*4, rows*6, None), ([0, 0], [0, float("nan")], rows, None),
            ([0, 0], [0, 0], [[False, 1, 0, 0]], None),
        ]:
            with self.assertRaises(ValueError):
                by_pairs(ref, solo, edges, target)

    def test_common_witness(self):
        for index, target, rival in [(271, "A", "E"), (416, "J", "D")]:
            out = one("qwen", index)
            self.assertEqual((out["target"], out["after"]["rival"]), (target, rival))
            self.assertEqual(out["before"]["target_nat"], out["after"]["target_nat"])
            self.assertLess(Fraction(out["after"]["lead"]), 0)
            self.assertGreater(Fraction(out["by_pair_count"][0]["lead"]), 0)
            self.assertGreater(Fraction(out["by_pair_count"][5]["lead"]), 0)
            self.assertEqual(out["after"]["lead"], out["by_pair_count"][4]["lead"])
