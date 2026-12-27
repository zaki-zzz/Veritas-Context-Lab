import unittest

from veritas.job_overlap import analyze, reconcile, replay


class JobAgreement(unittest.TestCase):
    def test_matching_and_set_agreement_differ(self):
        self.assertEqual(reconcile([0, 1], [1, 0], 0), ("one_job", (1, 0)))
        self.assertEqual(reconcile([0, 2], [1, 3], 0), ("disjoint", None))
        self.assertEqual(reconcile([0, 2], [1, 2], 0), ("both_jobs", (1, 1)))
        self.assertEqual(reconcile([0, 1], [0, 1], 0), ("already", (0, 0)))

    def test_item_one(self):
        r = replay("qwen", 1)
        self.assertEqual((r["earlier"], r["later"]), ([4, 9], [5, 6]))
        self.assertIsNone(r["witness"])
        self.assertEqual(r["recovers_later"], "label_only")

    def test_two_changes_needed(self):
        r = replay("qwen", 166)
        self.assertEqual(r["adjacent"], [2, 9])
        self.assertEqual(r["category"], "both_jobs")
        self.assertEqual(r["matching_agreements"], 78)
        self.assertEqual(r["witness"]["winner"], 1)
        self.assertEqual(r["recovers_later"], "neither")

    def test_observed_tie(self):
        tied = dict(reference=[-3.] * 10, pairs=[[i, j, -1., -1.] for i in range(10)
                                                    for j in range(i+1, 10)])
        with self.assertRaisesRegex(ValueError, "observed top tie"):
            analyze(tied, tied)

    def test_mixed_tie(self):
        def row(ref, line):
            return dict(prefix="a", cache="b", reference=ref, pairs=[[i, j, line[i], line[j]] for i in range(10)
                                              for j in range(i+1, 10)])
        tied = [-3.] * 10
        a = row([-2.] + tied[1:], tied)
        b = row(tied, [-3., -2.] + tied[2:])
        with self.assertRaisesRegex(ValueError, "mixed top tie"):
            analyze(a, b)
