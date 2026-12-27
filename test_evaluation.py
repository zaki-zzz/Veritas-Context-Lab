from copy import deepcopy
from fractions import Fraction as F
from pathlib import Path
import unittest

from veritas.calibration_audit import read
from veritas.evaluation_stats import paired, holm, policies, solo_leader, contrasts
from veritas.evaluation_audit import summarize
from veritas.heldout import validate, validate_plan, save, lock
from tempfile import TemporaryDirectory


class Evaluation(unittest.TestCase):
    def test_conditional_test(self):
        self.assertEqual(paired([True],[True])["exact_p"],"1")
        a = paired([True]*7+[False],[False]*7+[True])
        self.assertEqual((a["exact_p"],a["a_only"],a["b_only"],a["delta"]),("9/128",7,1,"3/4"))
        self.assertEqual(paired([False]*6,[True]*6)["exact_p"],"1/32")
        self.assertEqual(paired([False]*6,[True]*6)["paired_se"],0)
        with self.assertRaises(ValueError):
            paired([False],[1])

    def test_holm_stepdown(self):
        self.assertEqual(holm({"c":"1/25","b":"3/100","a":"1/100"}),
                         {"a":"3/100","b":"3/50","c":"3/50"})
        self.assertEqual(holm({"a":"1/2","b":"1/2","c":"1"}),dict(a="1",b="1",c="1"))
        with self.assertRaises(ValueError):
            holm({"a":-1})

    def test_rank_is_not_canonical_agreement(self):
        row = dict(target=2,initial=F(1,3),worst=F(1,5),bound=F(-1,5))
        p = policies(row,1,"1/3")
        self.assertFalse(p["guard"]["route"])
        self.assertTrue(p["guard"]["disagrees"])
        self.assertTrue(p["margin"]["route"])
        self.assertEqual(p["range"]["choice"],1)
        self.assertNotIn("margin",policies(row,1,None))
        self.assertTrue(policies(dict(row,worst=0),2,None)["guard"]["route"])
        self.assertTrue(policies(dict(row,worst=-1),2,None)["adjacent"]["released_loss"])

    def test_family(self):
        choices = policies(dict(target=1,initial=F(1),worst=F(1),bound=-1),2,"1")
        item = dict(qwen=dict(loss=True,miss=True,policies=choices),fp=dict(loss=False,miss=False))
        with self.assertRaises(ValueError):
            contrasts([item])
        result = contrasts([item]*1000)
        self.assertEqual(len(result),5)
        self.assertEqual(result["int8_vs_fp32_miss"]["a_only"],1000)
        self.assertEqual(F(result["range_vs_guard_route"]["holm_p"]),F(10,2**1000))

    def test_solo_order_cache_and_times(self):
        raw = Path("evidence/calibration-int8.jsonl").read_bytes().splitlines()
        plan,table = map(read,raw[:2])
        job = plan["process"]
        stamp = plan["tokens"][0]
        solo=[dict(choice=i,logp=-2.,logits="0"*64) for i in range(10)]
        times=dict(prefill=2,paired=table["elapsed_ms"]*10**6,solo=2,
                   total=table["elapsed_ms"]*10**6+10)
        row=dict(table=table,solo=solo,solo_first=True,solo_cache=table["cache"],timing_ns=times)
        validate(row,stamp,job)
        copy = deepcopy(row)
        copy["table"]["reference"] = [-3.0]*10
        self.assertEqual(solo_leader(copy),(0,True))
        for change in (dict(solo=solo[::-1]),dict(solo=solo[:-1]),dict(solo_cache="0"*64),
                       dict(timing_ns=dict(times,total=2)),dict(solo_first=False)):
            with self.assertRaises(ValueError):
                validate(dict(row,**change),stamp,job)
        with self.assertRaises(ValueError):
            validate(dict(row,solo=[dict(solo[0],logp=-1.),*solo[1:]]),stamp,job)
        with self.assertRaises(ValueError):
            validate_plan(plan)

    def test_incomplete_atomic_record(self):
        with TemporaryDirectory() as d:
            f=Path(d)/"0001.json"
            f.with_suffix(".tmp").write_bytes(b"fragment")
            with self.assertRaises(FileExistsError):
                save(f,{})
            self.assertFalse(f.exists())

    def test_key_join_and_abstention(self):
        a = policies(dict(target=1,initial=1,worst=-1,bound=-2),2,"1")
        rows = [dict(qid=q,loss=True,miss=False,initial_tie=False,
                     worst_tie=False,solo_tie=False,policies=a) for q in (5,7)]
        self.assertNotIn("correct",summarize(rows)["policies"]["full"])
        stats = summarize(rows,{5:1,7:2})["policies"]["guard"]
        self.assertEqual((stats["correct"],stats["gained"],stats["lost"]),(1,1,1))
        self.assertEqual(stats["route"],2)

    def test_locked_control(self):
        self.assertEqual(set(lock()["calibration"]),{"qwen","fp"})


if __name__=="__main__":
    unittest.main()
