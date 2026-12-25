"""Small native llama.cpp HTTP client. All connections use numeric loopback."""

import http.client
import ipaddress
import json
import math
import time
from urllib.parse import urlsplit


class ProtocolError(Exception):
    pass


def endpoint(url):
    parsed = urlsplit(url)
    if (parsed.scheme != "http" or not parsed.hostname or "@" in parsed.netloc
            or parsed.path not in ("", "/") or parsed.query or parsed.fragment
            or "%" in parsed.netloc or "\\" in parsed.netloc):
        raise ValueError("expected a loopback HTTP origin, e.g. http://127.0.0.1:8080")
    host = parsed.hostname
    if host == "localhost":
        host = "127.0.0.1"
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        raise ValueError("use localhost or a numeric loopback address") from None
    if not address.is_loopback or parsed.port == 0:
        raise ValueError("only loopback HTTP origins with a valid port are allowed")
    return str(address), parsed.port or 80


def events(response):
    """Decode SSE data fields, including multiline events and EOF flush."""
    fields = []
    for raw in response:
        line = raw.decode("utf-8").rstrip("\r\n")
        if not line:
            if fields:
                yield "\n".join(fields)
                fields.clear()
        elif line == "data" or line.startswith("data:"):
            value = line[5:]
            fields.append(value[1:] if value.startswith(" ") else value)
    if fields:
        yield "\n".join(fields)


def count(value):
    return value if type(value) is int and value >= 0 else None


def decode_rate(timing):
    tokens = count(timing.get("predicted_n"))
    ms = timing.get("predicted_ms")
    if tokens is not None and tokens > 1 and type(ms) in (int, float) and math.isfinite(ms) and ms > 0:
        return 1000 * tokens / ms
    return None


def parse_stream(response, start, clock):
    chunks = []
    first = None
    basis = None
    final = None
    for data in events(response):
        if not data.strip():
            continue
        if data.strip() == "[DONE]":
            break
        event = json.loads(data)
        if not isinstance(event, dict) or "error" in event:
            raise ProtocolError("invalid event or server stream error")
        content = event.get("content", "")
        if not isinstance(content, str):
            raise ProtocolError("invalid content in completion stream")
        ids = event.get("tokens")
        has_token = isinstance(ids, list) and ids and count(ids[0]) is not None
        if first is None and (content or has_token):
            first = clock() - start
            basis = "token_id" if has_token else "content"
        if content:
            chunks.append(content)
        if event.get("stop") is True:
            final = event
            break
    if final is None:
        raise ProtocolError("incomplete stream, missing native stop event")
    duration = clock() - start
    timing = final.get("timings")
    if not isinstance(timing, dict):
        timing = {}
    generated = count(final.get("tokens_predicted"))
    if generated is None:
        generated = count(timing.get("predicted_n"))
    truncated = final.get("truncated")
    return {
        "answer": "".join(chunks),
        "truncated": truncated if type(truncated) is bool else None,
        "evaluated_tokens": count(final.get("tokens_evaluated")),
        "prompt_n": count(timing.get("prompt_n")),
        "output_limited": final.get("stopped_limit") is True or final.get("stop_type") == "limit",
        "output_tokens": generated,
        "ttft_basis": basis,
        "ttft_ms": first * 1000 if first is not None else None,
        "elapsed_ms": duration * 1000,
        "tokens_per_s": generated / duration if generated is not None and duration > 0 else None,
        "decode_tokens_per_s": decode_rate(timing),
    }


class Client:
    def __init__(self, url, timeout=120.0, clock=time.perf_counter):
        self.host, self.port = endpoint(url)
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("timeout must be finite and positive")
        self.timeout = timeout
        self.clock = clock

    def post(self, path, payload, stream=False):
        body = json.dumps(payload, separators=(",", ":")).encode()
        connection = http.client.HTTPConnection(self.host, self.port, timeout=self.timeout)
        try:
            start = self.clock()
            connection.request("POST", path, body, {"Content-Type": "application/json"})
            with connection.getresponse() as response:
                if response.status != 200:
                    raise ProtocolError(f"{path} returned HTTP {response.status}")
                if stream:
                    return parse_stream(response, start, self.clock)
                return json.load(response)
        finally:
            connection.close()

    def tokenize(self, text, special):
        data = self.post("/tokenize", {"content": text, "add_special": special,
                                       "parse_special": False})
        tokens = data.get("tokens") if isinstance(data, dict) else None
        if not isinstance(tokens, list) or not tokens or any(count(t) is None for t in tokens):
            raise ProtocolError("expected nonempty integer token IDs from /tokenize")
        return tokens

    def complete(self, tokens, limit, seed):
        return self.post("/completion", {
            "prompt": tokens, "stream": True, "return_tokens": True, "n_predict": limit,
            "temperature": 0, "seed": seed, "cache_prompt": False,
            "stop": ["\n"],
        }, stream=True)

