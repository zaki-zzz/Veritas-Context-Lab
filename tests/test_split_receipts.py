import unittest
from unittest.mock import patch
from veritas import split_receipts as receipts


class ReceiptTests(unittest.TestCase):
    def test_offline_tables_and_direct_runs(self):
        jobs = receipts.replay()
        for job in jobs.values():
            self.assertEqual(job["calls"], 630)
            self.assertFalse(any(job["versus_table"].values()))
            self.assertFalse(any(job["repeat_layout_drift"].values()))
            self.assertFalse(any(r["hidden"] for r in job["rows"]))
        self.assertEqual([jobs[i]["table_vs_history"]["winners"] for i in ("1", "2")], [6, 2])
        rows = {r["item"]: r for r in jobs["2"]["rows"]}
        self.assertEqual(rows[416]["winners"], [[3], [3], [9], [9], [3], [3]])
        self.assertEqual(rows[416]["split_losses"], [True, True])
        self.assertTrue(rows[416]["extrema"][0].startswith("-"))
        self.assertEqual(rows[271]["split_losses"], [False, False])

    def test_requires_pinned_receipt(self):
        with patch.object(receipts, "FILES", {1: "0"*64}):
            with self.assertRaisesRegex(ValueError, "identity"):
                receipts.replay()
