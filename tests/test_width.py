"""Frozen follow-up counts and invariants, no inference required."""
from copy import deepcopy
import unittest

from veritas.width import schedule
from veritas.width_audit import BASE, read, summarize, verify


class WidthTest(unittest.TestCase):
    def test_release(self):
        self.assertEqual(len(list(schedule())), 240)
        result = verify()
        self.assertEqual([result["by_width"][k]["small_exact"] for k in ("8","10","12")],
                         [34,9,0])
        t = result["total"]
        self.assertEqual((t["small_flag"], t["flagged_exact"], t["flagged_exact_with_newline"],
                          t["flagged_exact_without_newline"]), (107,30,21,9))
        self.assertEqual((t["large_only"],t["both"],t["neither"],t["prefix_match"]),
                         (64,43,13,120))

    def test_invalid_export(self):
        rows = read(BASE/"pairs.json")
        for field,value in [("index",-1),("width",9),("position",1),("small_lf",3),
                            ("common_prefix",55),("sha",rows[1]["sha"]),("offset",1),
                            ("spaced_width",0),("answer","excluded")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                summarize([dict(rows[0],**{field:value})]+rows[1:])
        for subset in (rows[:-1], rows+[rows[0]]):
            with self.assertRaises(ValueError):
                summarize(subset)
        for key,value in [("cache_n",1),("evaluated",244),("flag",1),("predicted",11),
                          ("stop","unknown"),("answer","excluded")]:
            cases = deepcopy(rows)
            cases[0]["small"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                summarize(cases)
