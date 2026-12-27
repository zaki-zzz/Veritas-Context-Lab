import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from veritas.fallback_witnesses import check, replay, matchings


class FallbackWitnesses(unittest.TestCase):
    def test_replay(self):
        summary = check()
        self.assertEqual(summary["range_only_ids"],
                         [20,111,226,271,293,416,473,569,639,686,698,843,844,859])
        self.assertEqual(summary["different_solo_on_saved"], 0)
        self.assertEqual((summary["range_routes"], summary["exact_routes"]), (517,503))
        self.assertEqual(summary["conflicts"], {"leader paired with rival":4,
                         "rival paired with leader":7, "same third candidate":3})

    def test_tamper(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "bad"
            path.write_bytes(b"{}")
            with self.assertRaises(ValueError):
                replay(path)
            page = Path("fallback.html").read_text(encoding="utf8")
            path.write_text(page.replace('"leader": 7', '"leader": 5', 1), encoding="utf8")
            with self.assertRaises(ValueError):
                check(path)

    def test_disjoint_edges_and_margins(self):
        page = Path("fallback.html").read_text(encoding="utf8")
        rows = json.loads(page.split('id="data">')[1].split("</script>")[0])["cases"]
        self.assertEqual(len(rows), 14)
        for case in rows:
            s = case["scores"]
            def val(i, j):
                return int(s[i][j])
            target = case["leader"]
            self.assertEqual(target, max(range(10), key=lambda i: val(i,i^1)))
            self.assertEqual(target, max(range(10), key=lambda i: int(case["solo_scores"][i])))
            left, right = case["leader_min_edge"], case["rival_max_edge"]
            self.assertEqual(set(left) & set(right), {case["shared"]})
            self.assertLessEqual(val(*left), val(*right))
            # Independent search over simultaneous endpoint pairs. Disjoint
            # edges and the reverse endpoint of the same edge are feasible.
            minimum = min(val(target,j)-val(a,b)
                          for j in range(10) if j != target
                          for a in range(10) if a != target
                          for b in range(10) if b != a and
                          ((a,b)==(j,target) or {target,j}.isdisjoint((a,b))))
            self.assertGreater(minimum, 0)
            self.assertEqual(minimum / int(case["denominator"]), case["feasible_margin"])
        self.assertEqual(len(set(matchings(tuple(range(10))))), 945)
