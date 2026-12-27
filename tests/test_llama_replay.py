"""Exercise the two shared 3B rows and the aggregate replay contract offline."""
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import unittest

from veritas.llama_replay import check_summary, compare_rows


EVIDENCE = Path(__file__).resolve().parents[1] / "evidence"
LABELS = range(10)


def matchings(remaining):
    if not remaining:
        yield ()
        return
    j = remaining[-1]
    for k, i in enumerate(remaining[:-1]):
        for rest in matchings(remaining[:k] + remaining[k + 1:-1]):
            yield ((i, j),) + rest


SCHEDULES = tuple(matchings(tuple(LABELS)))


def enumerate_scores(row):
    """Score every complete matching independently with exact stored terms."""
    ref = list(map(Fraction, row["reference"]))
    endpoints = {}
    for i, j, x, y, *_ in row["pairs"]:
        endpoints[i, j] = x
        endpoints[j, i] = y
    totals = {(i, j): ref[i] + Fraction(x) for (i, j), x in endpoints.items()}
    target = max(LABELS, key=lambda i: totals[i, i ^ 1])
    winners, margins = [], []
    ties = 0
    for schedule in SCHEDULES:
        scores = [None] * 10
        for i, j in schedule:
            scores[i], scores[j] = totals[i, j], totals[j, i]
        best = max(scores)
        winners.append(scores.index(best))
        ties += scores.count(best) > 1
        margins.append(scores[target] - max(scores[i] for i in LABELS if i != target))
    return dict(winner=target, worst=str(min(margins)), top_ties=ties), winners, endpoints


class RowReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = json.loads((EVIDENCE / "llama-check.json").read_bytes())["records"]
        with (EVIDENCE / "calibration-llama.jsonl").open("rb") as stream:
            header = json.loads(next(stream))
            cls.fresh = [json.loads(row) for row in stream]
        cls.tokens = header["tokens"]

    def test_both_lengths_against_every_schedule(self):
        self.assertEqual(len(self.fresh), 200)
        self.assertEqual(len(self.old), 2)
        self.assertEqual(len(set(SCHEDULES)), 945)
        lengths = [token["length"] for token in self.tokens]
        extremes = {lengths.index(op(lengths)) + 1 for op in (min, max)}
        self.assertEqual({row["meta"]["index"] for row in self.old}, extremes)
        for old in self.old:
            index = old["meta"]["index"]
            new = self.fresh[index - 1]
            with self.subTest(index=index):
                before, winners_a, a = enumerate_scores(old)
                after, winners_b, b = enumerate_scores(new)
                report = compare_rows(old, new)
                for label, expected in (("old", before), ("new", after)):
                    for key, value in expected.items():
                        self.assertEqual(report[label][key], value)
                self.assertEqual(report["changed_winners"],
                                 sum(x != y for x, y in zip(winners_a, winners_b)))
                self.assertEqual(report["changed_reference"],
                                 sum(old["reference"][i] != new["reference"][i] for i in LABELS))
                self.assertEqual(report["changed_conditionals"], sum(a[k] != b[k] for k in a))

    def tied_pair(self):
        old = deepcopy(self.old[0])
        old["reference"] = [-1.0] * 10
        for edge in old["pairs"]:
            edge[2:4] = [-2.0**-54, -2.0**-54]
        old["repeat"] = old["pairs"][0].copy()
        new = deepcopy(old)
        new["meta"]["process"] = self.fresh[0]["meta"]["process"]
        return old, new

    def test_scalar_counts_and_ties_with_permuted_edges(self):
        old, new = self.tied_pair()
        # Two changes on one edge. Naively adding the reference rounds both
        # to -1. The exact decision instead changes in all 7!! completions.
        for edge in new["pairs"]:
            if edge[:2] == [2, 9]:
                edge[2:4] = [-2.0**-55, -3.0 * 2.0**-55]
        new["pairs"][1:] = reversed(new["pairs"][1:])
        result = compare_rows(old, new)
        self.assertEqual(result["changed_conditionals"], 2)
        self.assertEqual(result["changed_reference"], 0)
        self.assertEqual(result["changed_winners"], 105)
        self.assertEqual(result["old"]["winner"], 0)
        self.assertEqual(result["old"]["top_ties"], 945)
        self.assertEqual(result["new"]["top_ties"], 840)
        self.assertEqual(result["new"]["worst"], str(Fraction(-1, 2**55)))

    def test_changing_only_reference_can_switch_all_winners(self):
        old, new = self.tied_pair()
        new["reference"][3] = -0.5
        report = compare_rows(old, new)
        self.assertEqual(report["changed_reference"], 1)
        self.assertEqual(report["changed_conditionals"], 0)
        self.assertEqual(report["changed_winners"], 945)
        self.assertEqual(report["new"]["winner"], 3)
        self.assertEqual(report["new"]["worst"], "1/2")

    def test_metadata_must_match_except_for_process(self):
        old, new = self.tied_pair()
        changes = {key: old["meta"][key] + 1 for key in ("index", "qid", "length")}
        changes.update(input="0" * 64, process=old["meta"]["process"])
        for key, value in changes.items():
            bad = deepcopy(new)
            bad["meta"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                compare_rows(old, bad)

    def test_bad_edges_and_nonfinite_components(self):
        old, new = self.tied_pair()
        missing, duplicate, reverse, bad_ref, bad_score = [deepcopy(new) for _ in range(5)]
        missing["pairs"].pop()
        duplicate["pairs"][-1] = duplicate["pairs"][1]
        reverse["pairs"][-1][:2] = [9, 8]
        bad_ref["reference"][-1] = float("nan")
        bad_score["pairs"][-1][3] = float("-inf")
        for i, bad in enumerate((missing, duplicate, reverse, bad_ref, bad_score)):
            for left, right in ((old, bad), (bad, old)):
                with self.subTest(case=i, bad_first=left is bad), self.assertRaises(ValueError):
                    compare_rows(left, right)


class SummaryReplayTests(unittest.TestCase):
    def setUp(self):
        self.stored = json.loads((EVIDENCE / "llama-summary.json").read_bytes())
        self.offline = deepcopy(self.stored)
        del self.offline["correctness"]

    def test_real_digest_and_both_modes(self):
        digest = sha256((EVIDENCE / "calibration-llama.jsonl").read_bytes()).hexdigest()
        self.assertEqual(self.stored["sha256"], digest)
        self.assertIsNone(check_summary(deepcopy(self.stored), self.offline, False))
        self.assertIsNone(check_summary(self.stored, deepcopy(self.stored), True))

    def test_offline_changes_outside_correctness_are_detected(self):
        for field in ("sha256", "calls", "choices", "endpoints", "intersections", "extra"):
            bad = deepcopy(self.offline)
            if field == "sha256":
                bad[field] = "0" * 64
            elif field == "calls":
                del bad[field]
            elif field == "choices":
                bad[field]["winner_change_events"] += 1
            elif field == "endpoints":
                bad[field][0]["changed_pair_scores"] -= 1
            elif field == "intersections":
                bad[field]["strict_losses"]["000"] += 1
            else:
                bad[field] = 0
            with self.subTest(field=field), self.assertRaises(ValueError):
                check_summary(deepcopy(self.stored), bad, False)

    def test_offline_correctness_conservation(self):
        for field in ("correct_events", "wrong_to_other_wrong_events", "winner_change_items",
                      "correct_to_wrong_items", "initial_correct"):
            bad = deepcopy(self.stored)
            bad["correctness"][field] += 1
            with self.subTest(field=field), self.assertRaises(ValueError):
                check_summary(bad, deepcopy(self.offline), False)

    def test_keyed_comparison_needs_all_fields_even_when_counts_balance(self):
        bad = deepcopy(self.stored)
        bad["correctness"]["same_schedule_min_correct"] -= 1
        for actual in (bad, self.offline):
            with self.assertRaises(ValueError):
                check_summary(deepcopy(self.stored), actual, True)
        with self.assertRaises(ValueError):
            check_summary(self.offline, self.stored, True)
