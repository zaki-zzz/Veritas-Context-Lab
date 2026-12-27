import json
from pathlib import Path
import unittest

from proof_case import precision_jobs
from veritas import adjacent_precision as a


class PrecisionArchive(unittest.TestCase):
    def test_verified_receipts(self):
        expected = json.loads(Path("evidence/claim.json").read_bytes())["expected"]["precision_jobs"]
        data = precision_jobs()
        self.assertEqual(data, expected)
        for lane in data:
            self.assertEqual(lane["calls"], 5600)
            self.assertEqual(set(lane["contrasts"]), {"0:1", "3:2", "0:3", "1:2"})
            for k in ("0:1", "3:2"):
                self.assertLessEqual(lane["stable_switch"], lane["contrasts"][k]["top"])

    def test_incomplete_and_wrong_input(self):
        receipt = json.loads(Path("evidence/adjacent-1.json").read_bytes())
        del receipt["runs"][0]["records"][-1]
        with self.assertRaises(ValueError):
            a.verify(receipt, [])
        receipt["runs"][0]["records"][0]["meta"]["qid"] += 1
        with self.assertRaisesRegex(ValueError, "item or process"):
            a.verify(receipt, [])

    def test_same_count_can_hide_different_questions(self):
        # A remapped top set must remain visible even if label frequencies agree.
        x = dict(prefix="", cache="", letters=[], newline=[], outputs=[], top=[1])
        y = dict(x, top=[2])
        self.assertEqual(a.contrast([x, y], [y, x])["top"], 2)
