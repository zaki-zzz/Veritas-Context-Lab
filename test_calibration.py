"""Calibration stays separate from held-out evaluation and synthetic comparisons."""
import unittest
from copy import deepcopy
from fractions import Fraction as F
from pathlib import Path
from tempfile import TemporaryDirectory

from veritas.calibration_report import exact95
from proof_case import matchings, round_robin
from veritas.calibration import prompt, cohort, inputs
from veritas.calibration_audit import fit, outcome, read, validate_one, validate_plan, load


class Calibration(unittest.TestCase):
    def test_exact_limits(self):
        self.assertEqual(exact95(0,1),[0,975000])
        self.assertEqual(exact95(1,1),[25000,1000000])
        self.assertEqual(exact95(5,10),[187086,812914])
        for k,n in ((-1,1),(0,0),(3,2),(True,2)):
            with self.assertRaises(ValueError):
                exact95(k,n)

    def test_template(self):
        self.assertEqual(prompt(" 题? ",list("0123456789")),
                         " 题? \nA. 0\nB. 1\nC. 2\nD. 3\nE. 4\nF. 5\nG. 6\nH. 7\nI. 8\nJ. 9\nAnswer:")
        with self.assertRaises(ValueError):
            prompt("Q", list("ABCD"))

    def test_split(self):
        ids = {i for i,_ in cohort()}
        self.assertEqual(len(ids),200)
        self.assertTrue(ids.isdisjoint(i for i,_ in cohort("evaluation")))
        with self.assertRaises(ValueError):
            cohort("both")
        with self.assertRaisesRegex(ValueError, "source digest"):
            inputs(Path(__file__),None)

    def test_cutoff_uses_strict_losses_and_includes_equal_gaps(self):
        sample = [dict(initial=F(1,3), worst=F(-1,7)),
                  dict(initial=F(1,3), worst=F(0)),
                  dict(initial=F(1,3)+F(1,2**90), worst=F(0))]
        rest = [dict(initial=F(0),worst=F(0))]*197
        self.assertEqual(fit(sample+rest), dict(cutoff_exact="1/3",routed_on_calibration=199,
                                                strict_losses=1))
        self.assertEqual(fit(rest+rest[:3]),dict(cutoff_exact=None,
                                                routed_on_calibration=None,strict_losses=0))
        with self.assertRaisesRegex(ValueError,"200"):
            fit(rest)

    def test_proof_on_tied_table(self):
        record = dict(reference=[-3.0]*10, pairs=[[i,j,-2.0,-2.0] for i in range(10)
                                                for j in range(i+1,10)])
        result = outcome(record, list(matchings(range(10))),round_robin(list(range(10))))
        self.assertEqual((result["target"],result["worst"],result["missed"]),(0,0,False))

    def test_reject_drift(self):
        row = read(Path("results/replay/pairs/qwen.jsonl").read_bytes().splitlines()[0])
        stamp = dict(index=1,qid=1,length=8,input="a"*64)
        row.update(meta=dict(**stamp, process="a"*32), elapsed_ms=100)
        validate_one(row,stamp,"a"*32)
        for key, bad in (("meta",dict(row["meta"],qid=2)),("elapsed_ms",True),
                         ("after","b"*64),("pairs",row["pairs"][::-1]),
                         ("repeat",row["pairs"][1]),("reference",[-0.02]*10)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_one(dict(row,**{key:bad}),stamp,"a"*32)

    def test_committed_plan_is_calibration_only(self):
        plan, rows = load(Path("evidence/calibration-int8.jsonl"))
        validate_plan(plan)
        self.assertEqual(len(rows),200)
        bad = deepcopy(plan)
        bad["tokens"][0]["qid"] = cohort("evaluation")[0][0]
        for case in (bad,dict(plan,split="evaluation"),dict(plan,process="unknown")):
            with self.assertRaises(ValueError):
                validate_plan(case)
        with TemporaryDirectory() as d:
            Path(d,"plan.json").write_bytes(Path("evidence/calibration-int8.jsonl").read_bytes().splitlines()[0])
            with self.assertRaisesRegex(ValueError,"incomplete"):
                load(Path(d))


if __name__ == "__main__":
    unittest.main()
