"""Offline validator checks. Synthetic scores never leave this test process."""

from hashlib import sha256
from itertools import combinations
from pathlib import Path
import unittest
from unittest.mock import patch

from veritas import calibration_audit, smol_calibration as smol
from veritas.words import dump, metadata


def synthetic_row(stamp, process):
    pairs = [[i, j, -2.0, -2.0, "d" * 64, "e" * 64]
             for i, j in combinations(range(10), 2)]
    if stamp["index"] % 2 == 0:
        pairs.reverse()
    return dict(meta=dict(stamp, process=process), prefix="a" * 64,
                cache="b" * 64, before="c" * 64, after="c" * 64,
                reference=[-3.0] * 10, pairs=pairs, repeat=pairs[0].copy(),
                elapsed_ms=1)


class SmolCalibrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        archive = Path(__file__).resolve().parents[1] / "evidence/calibration-int8.jsonl"
        with archive.open("rb") as stream:
            cls.qwen = calibration_audit.read(stream.readline())
        calibration_audit.validate_plan(cls.qwen)

    def test_unmodified_commitment_rejects_qwen_even_if_relabelled(self):
        self.assertEqual(smol.TOKENS,
                         "5aeb52f54db6e75c558e29ed5b72a10dc82eeb0e6bc04f4e26b343484236811b")
        self.assertEqual(self.qwen["env"]["name"], "qwen")
        for env in (self.qwen["env"], metadata("smol")):
            with self.subTest(env=env["name"]), self.assertRaises(ValueError):
                smol.validate_plan(dict(self.qwen, env=env))

    def synthetic_fixture(self):
        # Reuse only the public calibration IDs and cohort identity. Patch the
        # token commitment for this test alone, keeping all checks active.
        tokens = [dict(index=i, qid=item["qid"], input=f"{i:064x}", length=8)
                  for i, item in enumerate(self.qwen["tokens"], 1)]
        process = "f" * 32
        plan = dict(self.qwen, env=metadata("smol"), tokens=tokens, process=process)
        commitment = sha256(dump(tokens).encode()).hexdigest()
        guard = patch.object(smol, "TOKENS", commitment)
        guard.start()
        self.addCleanup(guard.stop)
        return plan, [synthetic_row(stamp, process) for stamp in tokens]

    def test_complete_tied_run_needs_no_winner_change(self):
        plan, rows = self.synthetic_fixture()
        self.assertEqual(len(rows), 200)
        smol.validate_plan(plan)
        smol.validate_records(plan, rows)

    def test_header_enforced_even_when_rows_match(self):
        plan, rows = self.synthetic_fixture()
        for key, value in (("env", self.qwen["env"]),
                           ("env", dict(plan["env"], model="0" * 64)),
                           ("manifest", "0" * 64), ("source", "0" * 64),
                           ("split", "wrong"), ("process", "bad"), ("extra", 1)):
            bad = dict(plan, **{key: value})
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    smol.validate_plan(bad)
                with self.assertRaises(ValueError):
                    smol.validate_records(bad, rows)
        plan["tokens"][0]["length"] += 1
        rows[0]["meta"]["length"] += 1
        with self.assertRaises(ValueError):
            smol.validate_records(plan, rows)

    def test_missing_extra_reordered_or_mixed_records(self):
        plan, rows = self.synthetic_fixture()
        mixed = dict(rows[-1], meta=dict(rows[-1]["meta"], process="a" * 32))
        for name, bad in (("short", rows[:-1]), ("extra", rows + rows[:1]),
                          ("order", [rows[1], rows[0], *rows[2:]]),
                          ("process", rows[:-1] + [mixed])):
            with self.subTest(name=name), self.assertRaises(ValueError):
                smol.validate_records(plan, bad)

    def test_cache_repeat_pair_order_and_score_checks(self):
        plan, rows = self.synthetic_fixture()
        row = rows[1]  # Even indices measure edges in reverse order.
        edges = row["pairs"]
        wrong_order = edges[::-1]
        bad_score = edges[1].copy()
        bad_score[2], bad_score[4] = 0.5, "1" * 64
        variants = {
            "mutated cache": dict(after="0" * 64),
            "invalid cache digest": dict(cache="bad"),
            "repeat score": dict(repeat=edges[0][:2] + [-2.25] + edges[0][3:]),
            "repeat identity": dict(repeat=edges[1]),
            "pair order": dict(pairs=wrong_order, repeat=wrong_order[0]),
            "duplicate pair": dict(pairs=edges[:-1] + [edges[1]]),
            "positive log score": dict(pairs=[edges[0], bad_score, *edges[2:]]),
            "nonfinite": dict(reference=[float("nan")] * 10),
            "excess probability mass": dict(reference=[-0.1] * 10),
        }
        for name, fields in variants.items():
            with self.subTest(name=name), self.assertRaises(ValueError):
                smol.validate_records(plan, [rows[0], dict(row, **fields), *rows[2:]])
