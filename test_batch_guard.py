"""Cross-check every companion query and witness against enumeration."""
from itertools import combinations
from math import comb
from random import Random
import unittest

from veritas.batch_guard import certify_batches, _representatives


def partitions(nodes, b):
    if not nodes:
        yield ()
        return
    for rest in combinations(nodes[1:], b-1):
        group = (nodes[0],) + rest
        for tail in partitions([i for i in nodes if i not in group], b):
            yield (group,) + tail


def totals(table, schedule, k):
    values = [None] * k
    for group in schedule:
        for i,score in zip(group, table[group]):
            if values[i] is not None:
                raise ValueError("overlap")
            values[i] = score
    if None in values:
        raise ValueError("missing candidate")
    return values


def margin(row, i):
    return row[i] - max(row[:i]+row[i+1:])


class BatchGuardTests(unittest.TestCase):
    def test_six_candidate_wheel(self):
        table = {c:[-5,-5] for c in combinations(range(6),2)}
        for partner in range(1,6):
            table[0,partner][0] = -4 if partner == 5 else -2
        table[1,2][0] = -3
        order = list(range(6))
        margins, seen = [], set()
        for _ in range(5):
            groups = [tuple(sorted(x)) for x in zip(order[:3], reversed(order))]
            seen.update(groups)
            margins.append(margin(totals(table, groups, 6), 0))
            order[1:] = order[-1:] + order[1:-1]
        self.assertEqual(seen, set(table))
        self.assertEqual(margins, [1,1,3,3,3])
        result = certify_batches(table,6,2,0)
        self.assertEqual(result["margin"], -1)
        self.assertEqual(result["witness"], ((0,5),(1,2),(3,4)))

    def test_independent_exhaustive(self):
        rng = Random(20261227)
        for k,b in ((2,2),(3,3),(4,4),(6,2),(6,3),(8,4),(9,3),(12,4)):
            for scale in (1, 9):
                data = {c:tuple(rng.randrange(-scale,scale+1) for i in c)
                        for c in combinations(range(k), b)}
                rows = [totals(data, p, k) for p in partitions(list(range(k)), b)]
                for i in range(k):
                    result = certify_batches(data, k, b, i)
                    ref = min(margin(v,i) for v in rows)
                    self.assertEqual(result["margin"], ref)
                    self.assertEqual(margin(totals(data, result["witness"], k), i), ref)
                    self.assertEqual(result["state"], {0:"tie", -1:"loss", 1:"stable"}[
                        (ref>0)-(ref<0)])
                    self.assertLessEqual(result["retained"], comb(2*b-1,b))

    def test_external_maxima(self):
        for k,b in ((10,2),(12,3),(12,4)):
            groups = list(combinations(range(k), b))
            rng = Random(b)
            for _ in range(3):
                rng.shuffle(groups)
                table = {g:[rng.randrange(-40,25) for i in g] for g in groups}
                kept = _representatives(table, 0, b)
                for group in groups:
                    if 0 not in group:
                        continue
                    def maximum(candidates):
                        return max(max(table[c]) for c in candidates if set(group).isdisjoint(c))
                    self.assertEqual(maximum(kept), maximum(groups))

    def test_ties_one_group_and_arbitrary_precision(self):
        m = 2**150
        data = {(0,1,2):[m,m,m-1]}
        for i,value in enumerate((0,0,-1)):
            r = certify_batches(data,3,3,i)
            self.assertEqual((r["margin"], r["retained"]), (value,0))
        data[0,1,2][0] += 1
        self.assertEqual(certify_batches(data,3,3,0)["state"],"stable")

    def test_reject_bad_keys_values_or_dimensions(self):
        for table in ({}, {(2,0):[1,2]}, {(1,0):[1,2]}, {(0,0):[1,2]},
                      {(False,1):[1,2]}, {(0,1):[0]}, {(0,1):[1,True]},
                      {(0,1):[1.0,2]}, {("0",1):[1,2]}):
            with self.assertRaises(ValueError):
                certify_batches(table,2,2,0)
        for k,b,t in ((3,2,0),(1,1,0),(5,5,1),(2,2,2),(2,2,False),(2,2,-1)):
            with self.assertRaises(ValueError):
                certify_batches({(0,1):[1,2]}, k,b,t)
