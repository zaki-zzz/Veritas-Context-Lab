"""Replay both lane orders without fetching any data or running a model."""
from copy import deepcopy
from fractions import Fraction
from itertools import count
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from veritas import split_live as live


def example(lane, rows):
    # Test fixtures only. Deliberately reuse archived observations as the
    # nominal zero-drift control, then inject differences per test.
    process = str(lane) * 32
    items = []
    for index in live.order(lane):
        row = deepcopy(rows[index])
        row["table"]["meta"]["process"] = process
        layouts = [dict(**live.identity(index, step, name),
                        **deepcopy(live.project(row, live.LAYOUTS[name])))
                   for step, name in enumerate(live.ORDER[lane])]
        items.append(dict(live=row, layouts=layouts, calls=105))
    return dict(**live.header(lane, process), items=items)


class SplitLiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.rows = live.historical()

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "receipt.json"
        mock = patch.object(live, "historical", return_value=(self.plan, self.rows))
        mock.start()
        self.addCleanup(mock.stop)

    def replay(self, data, lane=1, digest=None):
        receipt = dict(data=data, sha256=digest or live.h.digest(live.dump(data)))
        self.path.write_bytes(live.dump(receipt).encode())
        return live.verify(lane, self.path)

    def test_projection(self):
        for lane, order in [(1, "PMSSMP"), (2, "SMPPMS")]:
            report = self.replay(example(lane, self.rows), lane)
            self.assertEqual(report["calls"], 630)
            self.assertFalse(any(report["versus_table"].values()))
            self.assertFalse(any(report["versus_history"].values()))
            self.assertFalse(any(report["repeat"].values()))
            self.assertFalse(any(report["table_vs_history"].values()))
            for item in report["items"]:
                self.assertEqual("".join(r["name"] for r in item["layouts"]), order)
                if item["index"] in (271, 416):
                    f = item["table"]
                    self.assertGreater(Fraction(f["leads"][0]), 0)
                    self.assertGreater(Fraction(f["leads"][5]), 0)
                    self.assertLess(Fraction(f["M"]["lead"]), 0)
                    self.assertEqual(f["M"]["lead"], f["leads"][4])
                    self.assertEqual(f["M"]["winners"], [4 if item["index"] == 271 else 3])

    def test_drift_and_ties_survive(self):
        data = example(1, self.rows)
        row = data["items"][1]
        last = row["layouts"][-1]
        last["prefix"], last["cache"] = "a"*64, "b"*64
        last["logp"] = [-1.0]*10
        last["reference"] = [-5.0]*10
        last["logits"] = ["c"*64]*10
        repeat = row["live"]["table"]["repeat"]
        repeat[2], repeat[4] = -80.0, "d"*64
        report = self.replay(data)
        self.assertEqual(report["table_repeat_changes"], 1)
        drift = dict(prefix=1, cache=1, reference=10, logp=10, logits=10, winners=1)
        for k in ("repeat", "versus_table", "versus_history"):
            self.assertEqual(dict(report[k]), drift)
        result = report["items"][1]["layouts"][-1]
        self.assertEqual(result["lead"], "0")
        self.assertEqual(result["winners"], list(range(10)))

    def test_reject_bad_receipts_even_after_rehash(self):
        clean = example(1, self.rows)
        with self.assertRaises(ValueError):
            self.replay(clean, lane=2)
        with self.assertRaises(ValueError):
            self.replay(clean, digest="0"*64)
        for mutation in (lambda d: d["items"].pop(),
                         lambda d: d.update(source="a"*64),
                         lambda d: d["items"].reverse(),
                         lambda d: d["items"][0].update(calls=104),
                         lambda d: d["items"][0]["layouts"].pop(),
                         lambda d: d["items"][0]["layouts"][0].update(name="M"),
                         lambda d: d["items"][0]["layouts"][0].update(extra="unwanted"),
                         lambda d: d["items"][0]["layouts"][0]["blocks"].reverse(),
                         lambda d: d["items"][0]["live"]["table"]["pairs"].pop()):
            data = deepcopy(clean)
            mutation(data)
            with self.assertRaises(ValueError):
                self.replay(data)

    def test_exact_sum_breaks_float_tie(self):
        raw = dict(reference=[-1.0]*10, logp=[-1.0]*10)
        raw["reference"][1] += 2**-53
        self.assertEqual(live.result(raw, 0),
                         dict(winners=[1], lead=str(Fraction(-1, 2**53))))

    def test_collector_branch_order(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("the live tensor adapter needs NumPy")
        tokens = dict(prompt=[11], common=[], words=list(range(10)), newline=10)
        inputs = [(stamp, tokens) for stamp in self.plan["tokens"]]
        trace = []

        def run(ids, past=None, save=False, batched=False):
            if save:
                trace.append([])
                return np.zeros((1, 12), np.float32), {"state": np.zeros((1, 1))}
            self.assertEqual(past["state"].shape[0], 2 if batched else 1)
            trace[-1].append(tuple(r[0] for r in ids) if batched else tuple(ids))
            return np.zeros((2, 1, 12) if batched else (1, 12), np.float32), {}

        setup = (live.metadata("qwen"), "qwen", None, run)
        with patch.object(live.h, "setup", return_value=setup), \
                patch.object(live.h, "inputs", return_value=inputs), \
                patch.object(live.h, "clock", side_effect=count(0, 1000000)):
            live.collect(2, None, None, self.path)
        report = live.verify(2, self.path)
        self.assertEqual([r["index"] for r in report["items"]], [417, 416, 415, 272, 271, 270])
        self.assertEqual(len(trace), 42)
        self.assertEqual(sum(1 + len(x) for x in trace), 630)
        for i in range(0, len(trace), 7):
            self.assertEqual(len(trace[i]), 56)
            self.assertEqual(trace[i+1:i+7], [list(live.LAYOUTS[k]) for k in "SMPPMS"])


if __name__ == "__main__":
    unittest.main()
