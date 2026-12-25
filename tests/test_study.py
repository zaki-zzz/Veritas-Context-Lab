"""No model, network access or CUDA dependency required."""
from collections import Counter
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from veritas import study as s
from veritas.records import Synthetic, run_grid, validate
from veritas.study_audit import load_study, stats, differences, export
from veritas.study_report import render


def row_for_test():
    row = next(run_grid(Synthetic("baseline"), "test", [512], [50], 1, 42, 32))
    # Model-independent measurements in temporary, in-memory test data.
    row.update(capacity=4096, block=0, model="fixture", rss_mib=2, wall_s=.04, retries=0)
    return row


class Experiment(unittest.TestCase):
    def test_unique_balanced_interleaving(self):
        models = list(s.WEIGHTS)[:2]
        plan = list(s.schedule(models))
        self.assertEqual(plan, list(s.schedule(models)))
        self.assertEqual(len(plan), 20)
        cases = [key + pair for key, grid in plan for pair in grid]
        self.assertEqual(len(cases), 360)
        self.assertEqual(len(set(cases)), 360)
        self.assertEqual(Counter(k[0] for k, _ in plan[::2]), dict.fromkeys(models, 5))
        for i in range(0, len(plan), 2):
            a, b = plan[i:i+2]
            self.assertNotEqual(a[0][0], b[0][0])
            self.assertEqual(a[0][1:], b[0][1:])
            self.assertEqual(a[1], b[1])
            cap = a[0][1]
            self.assertEqual({n for n, _ in a[1]}, {512, 2048, cap-64, cap-1, cap, cap*2})
        self.assertEqual(sum(len(g) for _, g in s.schedule(list(s.WEIGHTS)[2:])), 180)

    def test_flag_and_http400_are_separate(self):
        row = row_for_test()
        row.update(truncated=True, output_limited=True, outcome="truncated", evaluated_tokens=512)
        validate(row)
        self.assertEqual(s.summarize(row), "full_count_with_limit")
        row["evaluated_tokens"] -= 1
        self.assertEqual(s.summarize(row), "truncated")
        row["error"] = "ProtocolError: /completion returned HTTP 400"
        self.assertEqual(s.summarize(row), "http_400")
        row["error"] = "ProtocolError: /tokenize returned HTTP 400"
        self.assertEqual(s.summarize(row), "error")

    def test_table_excludes_ineligible(self):
        row = row_for_test()
        blocked = dict(row, outcome="truncated", truncated=True)
        values = stats([row, blocked])
        self.assertEqual(values["n"], 2)
        self.assertEqual(values["eligible"], 1)
        self.assertIsNone(stats([blocked])["hit_rate"])
        self.assertEqual(sum(vals for vals in [values["hit"], values["miss"]]), 1)

    def test_report_escapes_fields(self):
        row = row_for_test()
        row["model"] = "<img>"
        result = render(dict(updated="test", status="running", completed=1, total=360), [row])
        self.assertNotIn("<img>", result)
        self.assertIn("&lt;img&gt;", result)
        self.assertIn("1 of 360", result)
        self.assertIn("Full + limited", result)

    def test_checkpoint_abandoned_append(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "checkpoint"
            path.write_bytes(b'{"partial":')
            self.assertEqual(s.load_rows(path, set()), {})
            self.assertEqual(path.read_bytes(), b"")
            path.write_bytes(b"{invalid}\n")
            with self.assertRaises(ValueError):
                s.load_rows(path, set())

    def test_audit_short_grid(self):
        # This fixture mimics a server record only inside the temporary directory.
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            models = list(s.WEIGHTS)[:2]
            full = list(s.schedule(models))
            plan = [(k, g[:1]) for k, g in full[:2]]
            protocol = dict(schedule=plan, models={m:s.WEIGHTS[m] for m in models},
                            max_output=32, cpu_only=True, threads=5, seed=s.SCHEDULE_SEED,
                            server_sha256="0"*64)
            s.write_json(root / "protocol.json", protocol)
            data = []
            for i, ((model, cap, seed), [(length, pos)]) in enumerate(plan):
                row = next(run_grid(Synthetic("baseline"), s.label(model, cap),
                                    [length], [pos], 1, seed, 32))
                row.update(model=model, source="llama.cpp", capacity=cap,
                           wall_s=.1, rss_mib=1, ttft_basis="content", block=i, retries=0)
                data.append(row)
            path = root / "records.jsonl"

            def write(rows):
                path.write_bytes(b"".join((json.dumps(r)+"\n").encode() for r in rows))

            with patch("veritas.study_audit.schedule", return_value=plan):
                write(data[:1])
                with self.assertRaises(ValueError):
                    export(root, root / "incomplete")
                self.assertEqual(len(load_study(root, partial=True)[1]), 1)
                write(data)
                _, observed, _ = load_study(root)
                self.assertEqual(len(differences(observed)), 1)
                export(root, root / "finished")
                safe = json.loads((root / "finished/observations.jsonl").read_text().splitlines()[0])
                self.assertNotIn("answer", safe)
                self.assertNotIn("completed", safe)
                write(data[::-1])
                with self.assertRaisesRegex(ValueError, "order"):
                    load_study(root)
                data[-1]["prompt_sha256"] = "0"*64
                write(data)
                with self.assertRaisesRegex(ValueError, "unequal"):
                    load_study(root)
