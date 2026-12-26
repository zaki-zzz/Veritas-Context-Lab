"""Regression tests on measured scores. No model runtime or network."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
import sys
from unittest import TestCase
from unittest.mock import patch

from veritas import pairing, partner_guard
from veritas.pair_audit import ROOT, check_control, extensions, file_bytes, read
from veritas.words import inputs


class PairReplayTests(TestCase):
    def test_swaps_and_witness(self):
        example = read(file_bytes("ten.json"))
        out = pairing.report(example)
        self.assertEqual(out["swaps"], 72)
        a, b = out["witness"]
        self.assertEqual((a["top"], b["top"]), ((1,), (2,)))
        self.assertEqual(len(set(a["edges"]) & set(b["edges"])), 3)
        self.assertEqual([x["n"] for x in out["counts"]], [108, 12])
        wide = pairing.report(example, fixed=False)
        self.assertEqual(sum(x["n"] for x in wide["counts"]), 945)
        self.assertNotIn("swaps", wide)
        example["pairs"][-1] = example["pairs"][0]
        with self.assertRaises(ValueError):
            pairing.report(example)

    def test_cli_exit_codes(self):
        for module, file, args in [(pairing, "ten.json", ["--fail-on-change"]),
                                   (partner_guard, "grid.json", [])]:
            with self.subTest(file=file), redirect_stdout(StringIO()) as log:
                with patch.object(sys, "argv", ["audit", str(ROOT/file), *args]):
                    with self.assertRaises(SystemExit) as result:
                        module.main()
                    self.assertEqual(result.exception.code, 1)
                    self.assertIsInstance(json.loads(log.getvalue()), dict)
            with redirect_stderr(StringIO()), patch.object(sys, "argv", ["audit", str(ROOT/"control.json")]):
                with self.assertRaises(SystemExit) as result:
                    module.main()
                self.assertEqual(result.exception.code, 2)

    def test_comparison_runs_keep_their_own_prefix(self):
        q5 = read(file_bytes("qwen.jsonl").splitlines()[4])
        probe = read(file_bytes("control.json"))
        data, _ = extensions(q5, probe, inputs()[4])
        self.assertEqual(data["ubuntu"]["top"], [1 << 9] * 120)
        self.assertEqual(data["split"]["top"], [1 << 2] * 120)
        self.assertEqual(data["ubuntu"]["solo"], (9,))
        self.assertEqual(data["split"]["solo"], (2,))

    def test_replay_rejects_a_changed_reversed_edge(self):
        q5 = read(file_bytes("qwen.jsonl").splitlines()[4])
        probe = read(file_bytes("control.json"))
        check_control(probe, q5, probe["solo"])
        probe["runs"][-1]["pairs"][0][2] -= 0.1
        with self.assertRaisesRegex((ValueError, AssertionError), "replayed"):
            check_control(probe, q5, probe["solo"])
