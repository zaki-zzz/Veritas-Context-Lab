import json
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

from veritas.comparison import compare, pair, summary
from veritas.probes import Builder
from veritas.records import Synthetic, classify, load, validate
from veritas.report import render

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "fixtures" / "synthetic-baseline.jsonl"
CHANGED = ROOT / "fixtures" / "synthetic-candidate.jsonl"


def cli(*args):
    return subprocess.run([sys.executable, "-B", "-m", "veritas", *args],
                          cwd=ROOT, capture_output=True, text=True, timeout=10)


class ProbeTests(unittest.TestCase):
    def test_positions_and_length(self):
        builder = Builder(Synthetic.tokenize, 20, 1)
        for length in (1024, 65536):
            backgrounds = []
            for position in (0, 10, 50, 90, 100):
                prompt = builder.build(length, position)
                self.assertEqual(len(prompt.tokens), length)
                start, end = prompt.offset, prompt.offset + prompt.width
                self.assertEqual(prompt.tokens[start:end], builder.needle)
                self.assertEqual(bytes(prompt.tokens[1:]).count(prompt.expected.encode()), 1)
                space = length - len(builder.header) - len(builder.question) - prompt.width
                actual = start - len(builder.header)
                self.assertAlmostEqual(actual, space * position / 100, delta=0.50001)
                backgrounds.append(prompt.tokens[:start] + prompt.tokens[end:])
            self.assertTrue(all(bg == backgrounds[0] for bg in backgrounds))

    def test_grid_order_and_seed(self):
        builder = Builder(Synthetic.tokenize, 42, 1)
        builder.build(65536, 50)
        expected = builder.build(1024, 90)
        self.assertEqual(expected, Builder(Synthetic.tokenize, 42, 1).build(1024, 90))
        for seed, trial in ((43, 1), (42, 2)):
            other = Builder(Synthetic.tokenize, seed, trial).build(1024, 90)
            self.assertNotEqual(other.expected, expected.expected)
            self.assertNotEqual(other.digest, expected.digest)

    def test_small_budget(self):
        with self.assertRaisesRegex(ValueError, "at least"):
            Builder(Synthetic.tokenize, 42, 1).build(128, 50)


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.row = next(iter(load(BASE).values()))

    def test_evidence_precedence_including_correct_answers(self):
        row = self.row
        self.assertEqual(classify(dict(row, truncated=True)), "truncated")
        self.assertEqual(classify(dict(row, evaluated_tokens=1)), "input_shortfall")
        self.assertEqual(classify(dict(row, evaluated_tokens=99999)), "unverified")
        self.assertEqual(classify(dict(row, evaluated_tokens=None)), "hit")
        self.assertEqual(classify(dict(row, truncated=None)), "hit")
        unknown = dict(row, evaluated_tokens=None, truncated=None, prompt_n=row["length"])
        self.assertEqual(classify(unknown), "unverified")
        self.assertEqual(classify(dict(unknown, exact=False)), "unverified")
        self.assertEqual(classify(dict(row, output_limited=True)), "hit")

    def test_invalid_records(self):
        for change in ({"outcome": "miss"}, {"exact": False}, {"truncated": 0},
                       {"length": -1}, {"tokens_per_s": float("nan")}, {"case": "fake"},
                       {"answer": "The code is " + self.row["expected"]},
                       {"ttft_ms": 300000}, {"needle_start": 99999}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate(dict(self.row, **change))

    def test_regressions_and_denominators(self):
        result = compare(load(BASE), load(CHANGED), 20)
        self.assertEqual(result["status"], "regression")
        self.assertEqual(result["regressed_cases"], 5)
        self.assertEqual(result["candidate_summary"]["accuracy"], 3 / 5)
        self.assertEqual(result["scored_pairs"], 5)
        self.assertEqual(result["cases"]["42/1/4096/90"]["regressions"], ["lost scored input"])
        self.assertEqual(result["cases"]["42/1/1024/50"]["regressions"], ["retrieval regression"])
        self.assertEqual(result["cases"]["42/1/1024/10"]["regressions"],
                         ["slower first token", "lower throughput"])

    def test_incomparable_and_unscored(self):
        before = load(BASE)
        key = self.row["case"]
        after = load(BASE)
        after.pop(key)
        self.assertEqual(compare(before, after, 20)["status"], "incomplete")
        after[key] = dict(self.row, prompt_sha256="0" * 64)
        self.assertEqual(compare(before, after, 20)["status"], "incomplete")
        after[key] = dict(self.row, error="test error", outcome="error")
        self.assertEqual(compare(before, after, 20)["status"], "incomplete")
        with self.assertRaises(ValueError):
            compare(before, {key: dict(self.row, source="llama.cpp")}, 20)
        excluded = {key: dict(self.row, outcome="truncated", truncated=True)}
        self.assertIsNone(summary(list(excluded.values()))["accuracy"])
        self.assertEqual(compare(excluded, excluded, 20)["status"], "incomplete")

    def test_threshold_and_missing_metrics(self):
        before = dict(self.row, tokens_per_s=100, ttft_ms=100)
        after = dict(self.row, tokens_per_s=80, ttft_ms=120)
        self.assertFalse(pair(before, after, 20)["regressions"])
        self.assertEqual(len(pair(before, after, 19)["regressions"]), 2)
        self.assertIn("lost ttft_ms", pair(before, dict(after, ttft_ms=None), 20)["issues"])


class Markup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


class CLITests(unittest.TestCase):
    def test_fixtures_reproducible(self):
        for name, path in (("baseline", BASE), ("candidate", CHANGED)):
            run = cli("fixture", "--variant", name)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(run.stdout, path.read_text(encoding="utf-8"))
            for row in load(path).values():
                self.assertEqual(row["source"], "synthetic")
                self.assertIn("SYNTHETIC", row["label"])

    def test_comparison_exit_codes(self):
        self.assertEqual(cli("compare", BASE, BASE).returncode, 0)
        run = cli("compare", BASE, CHANGED)
        self.assertEqual(run.returncode, 1, run.stderr)
        self.assertEqual(json.loads(run.stdout)["status"], "regression")
        self.assertEqual(cli("compare", BASE, CHANGED, "--tolerance-pct", "nan").returncode, 2)

    def test_offline_end_to_end(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "result.jsonl"
            report = Path(directory) / "index.html"
            run = cli("fixture", "--seed", "0", "--trials", "2",
                      "--positions", "0,25,50,75,100", "-o", path)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(len(load(path)), 20)
            self.assertEqual(cli("fixture", "-o", path).returncode, 2)
            self.assertEqual(len(load(path)), 20)
            self.assertEqual(cli("compare", BASE, path).returncode, 2)
            run = cli("report", CHANGED, "--baseline", BASE, "-o", report)
            self.assertEqual(run.returncode, 0, run.stderr)
            html = report.read_text(encoding="utf-8")
            for expected in ("SYNTHETIC", "60.0%", "retrieval regression", "truncated"):
                self.assertIn(expected, html)

    def test_invalid_inputs(self):
        for arguments in (("fixture", "--positions", "101"), ("fixture", "--seed", "-1"),
                          ("fixture", "--lengths", "4096,4096"), ("fixture", "--trials", "0"),
                          ("run", "--label", "test", "--url", "http://other.invalid")):
            with self.subTest(arguments=arguments):
                result = cli(*arguments)
                self.assertEqual(result.returncode, 2)
                self.assertNotIn("Traceback", result.stderr)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.jsonl"
            first = BASE.read_text(encoding="utf-8").splitlines()[0] + "\n"
            for data in ("", first * 2, first + "oops", "{}", "[]",
                         first + CHANGED.read_text(encoding="utf-8")):
                path.write_text(data, encoding="utf-8")
                with self.assertRaises(ValueError):
                    load(path)

    def test_report_semantics_and_escaping(self):
        rows = load(CHANGED)
        first = next(iter(rows.values()))
        first["label"] = "</title><script>alert(1)</script>"
        first["answer"] = '<img src="missing">'
        doc = render(rows)
        self.assertIn("&lt;img", doc)
        parser = Markup()
        parser.feed(doc)
        tags = [name for name, _ in parser.tags]
        self.assertFalse(set(tags) & {"script", "link", "img", "iframe"})
        self.assertIn(("html", {"lang": "en"}), parser.tags)
        self.assertEqual(tags.count("h1"), 1)
        self.assertEqual(tags.count("table"), tags.count("caption"))
        self.assertGreaterEqual(tags.count("table"), 3)
        self.assertEqual({attrs["scope"] for tag, attrs in parser.tags if tag == "th"},
                         {"col", "row"})
        regions = [attrs for _, attrs in parser.tags if attrs.get("role") == "region"]
        self.assertEqual(len(regions), tags.count("table"))
        ids = {attrs.get("id") for _, attrs in parser.tags}
        for region in regions:
            self.assertEqual(region["tabindex"], "0")
            self.assertIn(region["aria-labelledby"], ids)
