"""Exercise the crossed schedule on existing archived outputs, without a model."""
import unittest
from copy import deepcopy
from unittest.mock import patch

from tests.test_int8_control import sample
from veritas import cpu_repeat as r


def lane(number):
    original = r.smoke()
    runs = []
    for i, (precision, order) in enumerate(r.PLAN):
        run = deepcopy(original)
        job = f"{number * 100 + i:032x}"
        rows = [deepcopy(run["records"]["SL".index(c)]) for c in order]
        for row in rows:
            row["meta"]["process"] = job
        run.update(process=job, slot=i, order=order, precision=precision,
                   probe=sample(precision), records=rows)
        runs.append(run)
    return dict(version=1, lane=number, cpu=dict(model="test", flags=["avx"]), runs=runs)


class Repeat(unittest.TestCase):
    def test_balanced(self):
        a, b = lane(1), lane(2)
        b["runs"][1]["probe"]["extreme"]["observed"][0] += 1
        b["runs"][1]["probe"]["extreme"]["errors"] = b["runs"][1]["probe"]["errors"] = 1
        result = r.verify(b, a)
        self.assertEqual(len(result["between"]), 20)
        self.assertEqual(result["lanes"]["2"]["controls"][1]["extreme"], 1)
        for summary in result["lanes"].values():
            tests = summary["contrasts"]
            self.assertEqual({k: len(v) for k, v in tests.items()},
                             dict(process=8, within=4, precision=10, order=8))
            self.assertFalse(any(row["scores_changed"] for group in tests.values() for row in group))
        self.assertFalse(any(row["changed_winners"] for row in result["between"]))

    def test_historical_changes(self):
        rows = r.history()
        self.assertEqual([(row["smoke"]["winner"], row["calibration"]["winner"],
                           row["delta"]["changed_winners"]) for row in rows],
                         [(6, 1, 945), (3, 1, 945)])

    def test_reject_invalid_runs(self):
        for broken in ("missing", "probe", "order", "process", "position", "metadata"):
            data = lane(1)
            runs = data["runs"]
            if broken == "missing":
                runs.pop()
            elif broken == "probe":
                runs[0]["probe"]["precision"] = "1"
            elif broken == "order":
                runs[0]["order"] = "LSLS"
            elif broken == "position":
                runs[0]["records"].reverse()
            elif broken == "metadata":
                data["cpu"]["host"] = "extra"
            else:
                runs[1]["process"] = runs[0]["process"]
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                r.verify(data)

    def test_worker_switch(self):
        stamps = r.llama.frozen_inputs()
        tokens = [None] * 200
        for stamp in stamps:
            tokens[stamp["index"]-1] = stamp, stamp["index"]
        source = r.smoke()
        def fake_measure(decode, index, meta):
            row = deepcopy(next(row for row in source["records"] if row["meta"]["index"] == index))
            row["meta"] = meta
            return row
        for slot in (0, 2):
            with patch.object(r.llama, "prepare", return_value=({}, [], tokens, None)) as prepare, \
                    patch("veritas.pair_run.measure", side_effect=fake_measure), \
                    patch.object(r.int8_control, "probe", side_effect=sample), \
                    patch.object(r, "perf_counter_ns", side_effect=range(0, 8000000, 1000000)):
                run = r.worker("root", "source", slot)
            prepare.assert_called_once_with("root", "source", x64_precision=slot == 2)
            self.assertEqual([row["meta"]["index"] for row in run["records"]],
                             [167, 99, 167, 99] if slot == 0 else [99, 167])
