import unittest

from veritas.budget import read
from veritas.host_compare import BASE, compare_hosts


class RepeatTests(unittest.TestCase):
    def setUp(self):
        self.rows = read(BASE/"pairs.json")

    def test_unordered_subset(self):
        result = compare_hosts(self.rows[:41][::-1])
        self.assertEqual((result["compared"], result["missing"]), (41, 79))
        self.assertEqual(result["common_flips"], 8)
        self.assertEqual(result["reference"], result["repeat"])
        self.assertEqual(result["different_rows"], 0)

    def test_missing_or_duplicate(self):
        for rows in ([], self.rows[:1]*2, [dict(self.rows[0], sha="x"*64)],
                     [dict(self.rows[0], source=self.rows[1]["source"])],
                     [dict(self.rows[0], size=float(self.rows[0]["size"]))],
                     [dict(self.rows[0], step=True)]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                compare_hosts(rows)

    def test_equal_totals_can_hide_swaps(self):
        # Swap the output of two different prompts while keeping all totals constant.
        a = self.rows[0]
        b = next(r for r in self.rows if r["full"]["exact"] != a["full"]["exact"])
        for k in ("full", "split", "common_prefix", "step"):
            a[k], b[k] = b[k], a[k]
        result = compare_hosts(self.rows)
        self.assertEqual(result["reference"], result["repeat"])
        self.assertEqual(result["different_rows"], 2)
        self.assertEqual(result["arm_differences"]["full"]["score"], 2)

    def test_stop_only_change(self):
        row = self.rows[0]
        row["split"].update(eos=True, newline=False)
        result = compare_hosts([row])
        self.assertEqual(result["different_rows"], 1)
        self.assertEqual(result["different_flip_status"], 0)
        self.assertEqual(result["arm_differences"]["split"], dict(score=0, length=0, stop=1))
