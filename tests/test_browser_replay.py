import json
import shutil
import subprocess
import unittest
from hashlib import sha256
from itertools import combinations

from proof_case import matchings, oracle, rational_batch
from veritas.browser_replay import ROOT, check, compact, expected, project, verify
from veritas.calibration_audit import load
from veritas.matching_guard import certify


def signed(payload):
    return {"payload": payload, "sha256": sha256(compact(payload).encode()).hexdigest()}


class ReplayProjectionTests(unittest.TestCase):
    def test_projection(self):
        self.assertEqual(check()["scores_per_item"], 90)

    def test_forged_receipt_after_rehash(self):
        data = project()
        p = expected(data, {"source": "int8", "item": 61, "schedule": 234})
        self.assertEqual((p["losses"], p["wheel_losses"]), (135, 0))
        self.assertEqual(p["gap"], p["minimum"])
        self.assertEqual(p["pairs"], [[0,3], [1,4], [2,8], [5,6], [7,9]])
        verify(signed(p))
        for key, value in [("losses", 134), ("gap", "0"), ("archive", "bad"),
                           ("leader", True), ("item", 200), ("schedule", -1),
                           ("totals", p["totals"][::-1])]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify(signed({**p, key: value}))

    def test_unattainable_selection(self):
        p = expected(project(), {"source": "layers", "target": 1, "batch": [0,1,2]})
        verify(signed(p))
        with self.assertRaises(ValueError):
            verify(dict(signed(p), sha256="0"*64))
        for key, val in [("target",5), ("batch",[0,1,1]), ("batch",[2,0,1]),
                         ("batch",[0,1,2,3]), ("peaks", ["0"]*3), ("score", "1")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify(signed({**p, key: val}))


@unittest.skipUnless(shutil.which("node"), "Node.js required for the browser engine comparison")
class BrowserAgreementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        output = subprocess.check_output(["node", "tests/browser_checks.cjs"], cwd=ROOT, timeout=90)
        cls.observed = json.loads(output)

    def test_every_signed_lead(self):
        h = sha256()
        schedules = list(matchings(range(10)))
        self.assertEqual(self.observed["comparisons"], 378000)
        for name in ("int8", "fp32"):
            _, records = load(ROOT / "evidence" / f"calibration-{name}.jsonl")
            for index, row in enumerate(records):
                ref = row["reference"]
                pairs = [p[:4] for p in row["pairs"]]
                denominator = max(v.as_integer_ratio()[1] for v in
                                  ref + [v for p in pairs for v in p[2:]])
                leader = certify(ref, pairs)["candidate"]
                gaps = []
                oracle(ref, pairs, schedules, None, observe=lambda _, g: gaps.append(str(g)))
                h.update((compact([name,index,leader,str(denominator),gaps])+"\n").encode())
        self.assertEqual(h.hexdigest(), self.observed["gaps"])

    def test_every_layer_result(self):
        h = sha256()
        fixture = json.loads((ROOT / "evidence/layer-inputs.json").read_bytes())
        n = 0
        counts = []
        for size in fixture["batches"]:
            seen = set()
            for batch in combinations(range(len(fixture["rows"])), size):
                peaks, sums = rational_batch(fixture["rows"],fixture["layers"],batch)
                n += size
                seen.update((target,peaks) for target in batch)
                row = [size, batch, list(map(str, peaks)), [str(sums[t]) for t in batch]]
                h.update((compact(row)+"\n").encode())
            counts.append(len(seen))
        self.assertEqual(n, self.observed["network"])
        self.assertEqual(counts, self.observed["counts"])
        self.assertEqual(h.hexdigest(), self.observed["activations"])

    def test_export_contract(self):
        for receipt in self.observed["selections"]:
            verify(receipt)
