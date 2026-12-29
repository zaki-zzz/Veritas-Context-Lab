"""Synthetic job wrappers replay public rows only. No inference or downloads."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tests.test_split_live import example
from veritas import split_order as order
from veritas.split_order import live, dump

CPU = dict(model="Example processor 32-Core", flags=["avx", "avx2"])


def seal(data):
    return dict(data=data, sha256=live.h.digest(dump(data)))


def mock_slot(lane, slot, rows):
    data = example(lane, rows)
    process = f"{slot + 100:032x}"
    data["process"] = process
    for r in data["items"]:
        r["live"]["table"]["meta"]["process"] = process
    return seal(data)


class SplitOrderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.rows = live.historical()

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "job.json"
        mock = patch.object(live, "historical", return_value=(self.plan, self.rows))
        mock.start()
        self.addCleanup(mock.stop)

    def receipts(self):
        return [mock_slot(l, i, self.rows) for i, l in enumerate([1, 2, 2, 1])]

    def check(self, packet, job=1):
        self.path.write_bytes(dump(packet).encode())
        return order.verify(job, self.path)

    def test_separate_worker_per_slot(self):
        for job, family, lanes in [(1, "Linux", "1221"), (2, "Linux", "2112"),
                                   (3, "Windows", "1221")]:
            calls = []

            def simulated(cmd, *, check):
                self.assertTrue(check)
                self.assertEqual(cmd[1:5], ["-B", "-m", "veritas.split_live", "collect"])
                lane = int(cmd[5])
                packet = mock_slot(lane, len(calls), self.rows)
                Path(cmd[-1]).write_bytes(dump(packet).encode())
                calls.append(str(lane))

            with patch.object(order.platform, "system", return_value=family), \
                    patch.object(order, "host", return_value=CPU), \
                    patch.object(order.subprocess, "run", side_effect=simulated):
                order.collect(job, Path("model"), Path("parquet"), self.path)
            self.assertEqual("".join(calls), lanes)
            report = order.verify(job, self.path)
            self.path.unlink()
            self.assertEqual(report["calls"], 2520)
            self.assertEqual(report["os"], family)
            self.assertEqual([(x["a"], x["b"]) for x in report["contrasts"]],
                             [(0, 1), (3, 2), (0, 3), (1, 2)])
            for contrast in report["contrasts"]:
                self.assertFalse(any(contrast["table"].values()))
                for frames in contrast["layouts"].values():
                    self.assertFalse(any(n for occurrence in frames for n in occurrence.values()))
            for slot in report["slots"]:
                self.assertEqual(sorted(r["index"] for r in slot["items"] if r["hidden"]),
                                 [271, 416])

    def test_match_by_index_and_occurrence(self):
        receipts = self.receipts()
        data = receipts[1]["data"]
        row = next(r for r in data["items"] if r["live"]["table"]["meta"]["index"] == 271)
        frame = row["layouts"][4]
        self.assertEqual(frame["name"], "M")
        frame["logits"][4] = "c"*64
        frame["logp"][4] = -90.0
        # Change a solo observation and a paired observation on the same item.
        row["live"]["solo"][4].update(logits="f"*64, logp=-91.0)
        pair = row["live"]["table"]["pairs"][2]
        pair[3], pair[5] = -98.0, "d"*64
        receipts[1] = seal(data)
        report = self.check(order.envelope(1, CPU, receipts))
        result = next(i for i in report["slots"][1]["items"] if i["index"] == 271)
        self.assertEqual(result["m_loss"], [True, False])
        self.assertEqual(result["pm_change"], [True, False])
        for i, contrast in enumerate(report["contrasts"]):
            affected = int(i in (0, 3))
            self.assertEqual(contrast["table"]["logits"], affected*2)
            self.assertEqual(contrast["table"]["logp"], affected*2)
            a, b = contrast["layouts"]["M"]
            self.assertEqual(a["logits"], 0)
            self.assertEqual(b["logits"], affected)
            self.assertEqual(b["logp"], affected)
            self.assertEqual(b["winners"], affected)

    def test_ties_and_changed_baseline(self):
        p = dict(name="P", winners=[1, 5], lead="-1")
        m = dict(name="M", winners=[1], lead="-1")
        item = dict(table=dict(leads=["0", "-1", "-1", "-1", "-1", "1"]),
                    layouts=[p, m, dict(m, winners=[0], lead="0"), p])
        order.classify(item)
        self.assertFalse(item["hidden"])
        self.assertEqual(item["m_loss"], [True, False])
        self.assertEqual(item["pm_change"], [False, True])

    def test_incomplete_duplicate_bad_cpu_and_wrong_lane(self):
        receipts = self.receipts()
        for r in (receipts[:-1], [*receipts[:3], receipts[0]], receipts[1:] + receipts[:1]):
            with self.assertRaises(ValueError):
                self.check(order.envelope(1, CPU, r))
        for info in (dict(CPU, model="/private"), dict(CPU, flags=["extra"]),
                     dict(CPU, device=0)):
            with self.assertRaises(ValueError):
                self.check(order.envelope(1, info, receipts))
        with self.assertRaises(ValueError):
            self.check(order.envelope(1, CPU, receipts), job=3)
        packet = order.envelope(1, CPU, receipts)
        packet["data"]["cpu"] = dict(CPU, flags=[])
        with self.assertRaises(ValueError):
            self.check(packet)


if __name__ == "__main__":
    unittest.main()
