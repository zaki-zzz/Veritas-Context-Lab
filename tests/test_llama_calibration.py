"""Synthetic validation and three-way membership checks, without inference."""

from itertools import combinations
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
from pathlib import Path
import unittest

from tests.test_smol_calibration import synthetic_row
from veritas import llama_calibration as mod


class LlamaCalibrationTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1] / "evidence"
        self.smoke = json.loads((root / "llama-check.json").read_bytes())
        tokens = json.loads((root / "llama-inputs.json").read_bytes())["calibration"]
        self.plan = {key: self.smoke[key] for key in ("graph", "weights", "runtime")}
        self.plan.update(process="a" * 32, tokens=tokens, split="calibration")
        self.rows = [synthetic_row(stamp, self.plan["process"]) for stamp in tokens]

    def test_complete_fresh_run_can_differ_from_both_smoke_scores(self):
        self.assertEqual(len(self.rows), 200)
        for old in self.smoke["records"]:
            fresh = self.rows[old["meta"]["index"] - 1]
            self.assertEqual(fresh["meta"]["qid"], old["meta"]["qid"])
            self.assertNotEqual(fresh["reference"], old["reference"])
        self.assertIsNone(mod.validate_records(self.plan, self.rows))

    def test_stop_before_first_measurement_preserves_incomplete_plan(self):
        args = (self.plan["graph"], self.plan["runtime"],
                [(s, None) for s in self.plan["tokens"]], None)
        with TemporaryDirectory() as base, patch.object(mod.llama, "prepare", return_value=args):
            path = Path(base) / "run"
            (path.parent / "STOP").touch()
            with self.assertRaises(SystemExit):
                mod.collect(None, None, path)
            self.assertEqual(list(path.iterdir()), [path / "plan.json"])
            with self.assertRaises(ValueError):
                mod.verified_rows(path)
            with self.assertRaises(ValueError):
                mod.collect(None, None, path)

    def test_cross_process_differences_reported(self):
        diff = mod.endpoint_drift(self.rows)
        self.assertEqual([x["index"] for x in diff], [167, 99])
        for item in diff:
            self.assertFalse(item["identical_reference"])
            self.assertEqual(item["changed_pair_scores"], 45)

    def test_plan_identity(self):
        for field, value in (("split", "wrong"), ("weights", "0" * 64),
                             ("graph", dict(self.plan["graph"], manifest="0" * 64)),
                             ("runtime", ["0.0.0", "0.0.0"]), ("extra", 123)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                mod.validate_records(dict(self.plan, **{field: value}), self.rows)
        incomplete = self.plan.copy()
        del incomplete["weights"]
        with self.assertRaises(ValueError):
            mod.validate_records(incomplete, self.rows)
        # Agreement between header and row cannot substitute for the token lock.
        self.plan["tokens"][0]["length"] += 1
        self.rows[0]["meta"]["length"] += 1
        with self.assertRaises(ValueError):
            mod.validate_records(self.plan, self.rows)

    def test_no_smoke_reuse_or_mixed_processes(self):
        for job in (self.smoke["process"], "malformed"):
            rows = [dict(row, meta=dict(row["meta"], process=job)) for row in self.rows]
            with self.subTest(job=job), self.assertRaises(ValueError):
                mod.validate_records(dict(self.plan, process=job), rows)
        for old in self.smoke["records"]:
            rows = self.rows.copy()
            rows[old["meta"]["index"] - 1] = old
            with self.subTest(index=old["meta"]["index"]), self.assertRaises(ValueError):
                mod.validate_records(self.plan, rows)
        self.rows[-1]["meta"]["process"] = "b" * 32
        with self.assertRaises(ValueError):
            mod.validate_records(self.plan, self.rows)

    def test_row_count_and_order(self):
        rows = self.rows
        for invalid in (rows[:-1], rows + rows[:1], rows[::-1], rows[:-1] + rows[:1]):
            with self.subTest(count=len(invalid)), self.assertRaises(ValueError):
                mod.validate_records(self.plan, invalid)

    def test_last_row_evidence_checked(self):
        last = self.rows[-1]
        for field, value in (("after", "0" * 64), ("elapsed_ms", 0),
                             ("repeat", last["pairs"][1]), ("pairs", last["pairs"][:-1]),
                             ("reference", [-0.1] * 10)):
            bad = dict(last, **{field: value})
            with self.subTest(field=field), self.assertRaises(ValueError):
                mod.validate_records(self.plan, self.rows[:-1] + [bad])


def option_row(qid, result):
    # Option 0 wins the adjacent pairing. Option 1 can catch it on 13
    # (sampled by the wheel) or beat it on 12 (outside the wheel).
    pairs = []
    for i, j in combinations(range(4), 2):
        score = -2.0 if i == 0 else -3.0
        if (i, j) == (1, 3):
            score = {"tie": -2.0, "visible": -1.0, "hidden": -3.0}[result]
        if (i, j) == (1, 2) and result == "hidden":
            score = -1.0
        pairs.append([i, j, score, -3.0])
    return dict(meta=dict(qid=qid), reference=[-3.0] * 4, pairs=pairs)


class MembershipTests(unittest.TestCase):
    wheel = [((0, 2), (1, 3))]

    def test_asymmetric_counts_for_all_eight_masks(self):
        arms = ([], [], [])
        for mask in range(8):
            for copy in range(mask + 1):
                qid = len(arms[0])
                state = "hidden" if copy else "visible"
                for arm, bit in zip(arms, f"{mask:03b}"):
                    arm.append(option_row(qid, state if bit == "1" else "tie"))
        # One visible example in each group gives eight rows with zero misses.
        self.assertEqual(mod.memberships(*arms, self.wheel), {
            "strict_losses": {f"{m:03b}": m + 1 for m in range(8)},
            "missed_by_wheel": {f"{m:03b}": 8 if m == 0 else m for m in range(8)},
        })

    def test_same_question_can_be_visible_tied_and_missed(self):
        arms = [[option_row(1, state)] for state in ("visible", "tie", "hidden")]
        result = mod.memberships(*arms, self.wheel)
        self.assertEqual(result["strict_losses"]["101"], 1)
        self.assertEqual(result["missed_by_wheel"]["001"], 1)

    def test_ties_only_preserve_zero_counts(self):
        arm = [option_row(1, "tie")]
        zeros = {f"{m:03b}": int(m == 0) for m in range(8)}
        self.assertEqual(mod.memberships(arm, arm, arm, self.wheel),
                         {"strict_losses": zeros, "missed_by_wheel": zeros})

    def test_unique_aligned_nonempty_ids(self):
        arm = [option_row(i, "tie") for i in (1, 2)]
        for invalid in (([], [], []), (arm * 2, arm * 2, arm * 2),
                        (arm[::-1], arm, arm), (arm, arm[::-1], arm),
                        (arm, arm, arm[::-1]), (arm, arm, arm[:1])):
            with self.assertRaises(ValueError):
                mod.memberships(*invalid, self.wheel)
