import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from veritas.matched import (FIELDS, design, records, reference, request, public_row,
                             summarize)
from veritas.probes import Prompt, code


class MatchedStudy(unittest.TestCase):
    def setUp(self):
        self.prompts = reference()
        self.rows = [
            dict(**m, sha=self.prompts[m["seed"], m["position"]], exact=False,
                 truncated=m["capacity"] == 4096, evaluated=4095, prompt_n=4095,
                 cache_n=0, predicted=1, first_group=0, stop_type="limit")
            for m in records()
        ]

    def test_matched_grid(self):
        self.assertEqual(len(self.prompts), 15)
        self.assertEqual(len(list(design())), 10)
        self.assertEqual(len(self.rows), 60)
        self.assertEqual(len({(x["capacity"], x["limit"], x["sha"]) for x in self.rows}), 60)
        stats = summarize(self.rows)
        self.assertEqual(stats["same_first"], 15)
        for cell in stats["cells"].values():
            self.assertEqual((cell["n"], cell["limited"], cell["exact"]), (15, 15, 0))
        self.rows[1]["first_group"] = 1
        self.assertEqual(summarize(self.rows)["same_first"], 14)

    def test_invalid_export(self):
        for change in (dict(prompt_n=4094), dict(cache_n=1), dict(exact=1),
                       dict(first_group=1), dict(block=True), dict(evaluated=0),
                       dict(sha="0" * 64), dict(answer="text"), dict(stop_type="other"),
                       dict(predicted=33), dict(truncated="false")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                summarize([{**self.rows[0], **change}] + self.rows[1:])
        for invalid in (self.rows[:-1], self.rows[1:] + self.rows[:1],
                        self.rows[:1] + self.rows[:-1]):
            with self.assertRaises(ValueError):
                summarize(invalid)

    def test_native_stream_then_redaction(self):
        meta = next(records())
        expected = code(meta["seed"], 1, "answer")
        probe = Prompt([1, 2], expected, 0, 1, self.prompts[meta["seed"], meta["position"]])
        parts = [dict(tokens=[22], content=" ", stop=False),
                 dict(tokens=[33], content=expected, stop=False),
                 dict(stop=True, tokens_evaluated=4095, tokens_predicted=2,
                      truncated=False, stop_type="word",
                      timings=dict(prompt_n=4095, predicted_n=2, cache_n=0))]
        body = "".join("data: " + json.dumps(v) + "\n\n" for v in parts)
        with patch("veritas.matched.http.client.HTTPConnection") as conn:
            response = io.BytesIO(body.encode())
            response.status = 200
            conn.return_value.getresponse.return_value = response
            args = type("Backend", (), dict(host="127.0.0.1", port=1))
            raw = request(args, probe, meta["seed"], meta["limit"])
            conn.return_value.close.assert_called_once()
        data = {**meta, **raw}
        safe = public_row(data, meta, self.prompts, {})
        self.assertEqual(set(safe), FIELDS)
        self.assertNotIn(expected, json.dumps(safe))
        self.assertTrue(safe["exact"])
        self.assertEqual(safe["first_group"], 0)
        for bad in (dict(token_ids=[22]), dict(answer="wrong"), dict(seed=91)):
            with self.assertRaises(ValueError):
                public_row({**data, **bad}, meta, self.prompts, {})

    def test_incomplete_stream(self):
        with patch("veritas.matched.http.client.HTTPConnection") as conn:
            response = io.BytesIO(b'data: {"tokens":[1]}\n\ndata: [DONE]\n\n')
            response.status = 200
            conn.return_value.getresponse.return_value = response
            args = type("Backend", (), dict(host="127.0.0.1", port=1))
            with self.assertRaises(ValueError):
                request(args, Prompt([1], "value", 0, 1, "sha"), 1, 1)
