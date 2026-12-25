import io
import json
import os
import re
import socketserver
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from http.server import BaseHTTPRequestHandler
from unittest.mock import patch

from veritas.__main__ import main
from veritas.client import Client, ProtocolError, endpoint, parse_stream
from veritas.records import validate


def sse(*items):
    return b"".join(b"data: " + json.dumps(item).encode() + b"\r\n\r\n" for item in items)


class StreamingTests(unittest.TestCase):
    def test_first_token_ignores_comments_and_empty_events(self):
        data = (b": heartbeat\r\n\r\ndata: {\"content\":\r\ndata: \"\"}\r\n\r\n"
                + sse({"content": "", "tokens": [0]}, {"content": "ab"},
                      {"content": "c", "stop": True, "tokens_predicted": 10,
                       "tokens_evaluated": 400, "truncated": False,
                       "timings": {"prompt_n": 12, "predicted_n": 10, "predicted_ms": 250}}))
        row = parse_stream(io.BytesIO(data), 10, iter([10.125, 10.5]).__next__)
        self.assertEqual(row["ttft_ms"], 125)
        self.assertEqual(row["ttft_basis"], "token_id")
        self.assertEqual(row["elapsed_ms"], 500)
        self.assertEqual(row["tokens_per_s"], 20)
        self.assertEqual(row["decode_tokens_per_s"], 40)
        self.assertEqual(row["evaluated_tokens"], 400)
        self.assertEqual(row["prompt_n"], 12)
        self.assertEqual(row["answer"], "abc")

    def test_content_fallback_and_no_count(self):
        stream = io.BytesIO(sse({"content": " "}, {"content": "text", "stop": True}))
        row = parse_stream(stream, 2, iter([2.25, 3]).__next__)
        self.assertEqual(row["ttft_ms"], 250)
        self.assertEqual(row["ttft_basis"], "content")
        self.assertIsNone(row["tokens_per_s"])
        self.assertIsNone(row["evaluated_tokens"])
        self.assertIsNone(row["truncated"])

    def test_empty_streamed_answer(self):
        row = parse_stream(io.BytesIO(sse({"stop": True, "timings": {"predicted_n": 0}})),
                           1, lambda: 1)
        self.assertIsNone(row["ttft_ms"])
        self.assertIsNone(row["tokens_per_s"])
        self.assertEqual(row["output_tokens"], 0)

    def test_stream_errors_are_not_answers(self):
        for body in (sse({"content": "partial"}), b"data: [DONE]\n\n",
                     sse({"error": "failed"}), b"data: broken\n\n",
                     sse({"content": [], "stop": True})):
            with self.subTest(body=body), self.assertRaises((ProtocolError, ValueError)):
                parse_stream(io.BytesIO(body), 0, lambda: 1)

    def test_origin_restrictions(self):
        self.assertEqual(endpoint("http://localhost:8000/"), ("127.0.0.1", 8000))
        self.assertEqual(endpoint("http://[::1]"), ("::1", 80))
        self.assertEqual(endpoint("http://127.1.2.3"), ("127.1.2.3", 80))
        for origin in ("http://remote.invalid", "http://127.0.0.1@remote.invalid",
                       "http://user@127.0.0.1", "https://localhost", "http://0.0.0.0",
                       "http://127.0.0.1.example", "http://[::]", "http://localhost:0",
                       "http://localhost/api", "http://localhost?query", "file:///tmp/foo"):
            with self.subTest(origin=origin), self.assertRaises(ValueError):
                Client(origin)


class MockServer(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.calls.append((self.path, data))
        if self.server.mode == "redirect":
            self.send_response(307)
            self.send_header("Location", "/unexpected")
            self.end_headers()
            return
        if self.path == "/tokenize":
            tokens = list(data["content"].encode())
            if data["add_special"]:
                tokens.insert(0, 256)
            if self.server.mode == "bad_tokens":
                tokens = [True]
            body = json.dumps({"tokens": tokens}).encode()
            kind = "application/json"
        elif self.path == "/completion":
            tokens = data["prompt"]
            text = bytes(tokens[1:]).decode()
            target = re.search(r"code for archive (\w+)\?", text)[1]
            expected = re.search(r"Archive " + target + r" \| access code (\w+)", text)[1]
            index = self.server.completions
            self.server.completions += 1
            answer = expected if index == 0 else "incorrect"
            body = sse({"content": answer[:3]}, {"content": answer[3:]})
            final = {"stop": True, "truncated": index == 2, "tokens_predicted": 7,
                     "tokens_evaluated": len(tokens), "timings": {"prompt_n": 1}}
            if index == 3:
                final["tokens_evaluated"] -= 32
            if index == 4:
                final = {"stop": True, "timings": {"prompt_n": 1}}
            if index == 5:
                final["stop_type"] = "limit"
            if index != 6:
                body += sse(final)
            kind = "text/event-stream"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", kind)
        if kind == "text/event-stream":
            self.send_header("Transfer-Encoding", "chunked")
            self.end_headers()
            for i in range(0, len(body), 17):
                chunk = body[i:i + 17]
                self.wfile.write(f"{len(chunk):x}\r\n".encode() + chunk + b"\r\n")
            self.wfile.write(b"0\r\n\r\n")
        else:
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)


class LoopbackTests(unittest.TestCase):
    def setUp(self):
        server = socketserver.TCPServer(("127.0.0.1", 0), MockServer)
        self.server = server
        server.calls = []
        server.completions = 0
        server.mode = "normal"
        self.url = "http://127.0.0.1:" + str(server.server_address[1])
        thread = threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)

    def test_run_full_cli_against_stub(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, {"HTTP_PROXY": "http://127.0.0.1:1"}), \
                redirect_stdout(stdout), redirect_stderr(stderr):
            status = main(["run", "--url", self.url, "--label", "offline mock",
                           "--lengths", "512", "--positions", "0,10,30,40,50,60,70,100"])
        self.assertEqual(status, 2)
        self.assertIn("incomplete stream", stderr.getvalue())
        rows = [json.loads(line) for line in stdout.getvalue().splitlines()]
        self.assertEqual([r["outcome"] for r in rows],
                         ["hit", "miss", "truncated", "input_shortfall", "unverified",
                          "output_limit", "error", "miss"])
        for row in rows:
            validate(row)
        self.assertEqual(rows[0]["output_tokens"], 7)
        self.assertGreater(rows[0]["tokens_per_s"], 0)
        self.assertEqual(rows[0]["ttft_basis"], "content")
        self.assertEqual(rows[0]["source"], "llama.cpp")
        self.assertTrue(rows[0]["exact"])
        self.assertIsNone(rows[4]["evaluated_tokens"])
        self.assertIsNone(rows[6]["exact"])
        parts = [data for path, data in self.server.calls if path == "/tokenize"]
        self.assertEqual([p["add_special"] for p in parts], [True, False, False, False])
        prompts = [d for path, d in self.server.calls if path == "/completion"]
        self.assertEqual(len(prompts), len(rows))
        for data in prompts:
            self.assertTrue(data["stream"])
            self.assertFalse(data["cache_prompt"])
            self.assertEqual(data["temperature"], 0)
            self.assertEqual(len(data["prompt"]), 512)
            self.assertEqual(data["prompt"][0], 256)

    def test_no_redirect(self):
        self.server.mode = "redirect"
        with self.assertRaisesRegex(ProtocolError, "307"):
            Client(self.url).tokenize("example", True)
        self.assertEqual(len(self.server.calls), 1)

    def test_rejects_bad_tokens(self):
        self.server.mode = "bad_tokens"
        with self.assertRaisesRegex(ProtocolError, "integer"):
            Client(self.url).tokenize("example", True)
