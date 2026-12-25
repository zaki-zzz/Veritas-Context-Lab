"""Run one grid, classify evidence, and validate persisted records."""

import http.client
import json
import math
import re
from dataclasses import asdict

from .client import ProtocolError, count
from .probes import Builder, Case

METRICS = ("ttft_ms", "elapsed_ms", "tokens_per_s", "decode_tokens_per_s")
COUNTS = ("evaluated_tokens", "prompt_n", "output_tokens")
OBSERVATIONS = (*METRICS, *COUNTS, "answer", "truncated", "output_limited", "ttft_basis")
SCORED = ("hit", "miss")


def classify(row):
    if row["error"] is not None:
        return "error"
    if row["truncated"] is True:
        return "truncated"
    seen = row["evaluated_tokens"]
    if seen is not None and seen < row["length"]:
        return "input_shortfall"
    if seen is not None and seen > row["length"]:
        return "unverified"
    if seen is None and row["truncated"] is not False:
        return "unverified"
    if row["exact"]:
        return "hit"
    if row["output_limited"]:
        return "output_limit"
    return "miss"


class Synthetic:
    """Byte-token test data. Never contacts a model."""

    def __init__(self, variant):
        self.variant = variant

    @staticmethod
    def tokenize(text, special):
        return ([256] if special else []) + list(text.encode())

    def simulate(self, case, expected):
        changed = self.variant == "candidate"
        truncated = changed and case.position >= 90 and case.length >= 4096
        miss = changed and 40 <= case.position <= 60
        delay = 40 + case.length / 64 + case.trial
        if changed and case.position <= 10:
            delay *= 2
        elapsed = delay + 120
        return {
            "answer": "000000000000" if miss or truncated else expected,
            "truncated": truncated,
            "evaluated_tokens": case.length - (256 if truncated else 0),
            "prompt_n": None,
            "output_limited": False,
            "output_tokens": 6,
            "ttft_basis": "simulated",
            "ttft_ms": delay,
            "elapsed_ms": elapsed,
            "tokens_per_s": 6000 / elapsed,
            "decode_tokens_per_s": 50.0,
        }


def run_grid(backend, label, lengths, positions, trials, seed, limit):
    synthetic = isinstance(backend, Synthetic)
    for trial in range(1, trials + 1):
        builder = None
        for length in lengths:
            for position in positions:
                case = Case(seed, trial, length, position)
                row = {
                    "schema": 1, "case": case.key, **asdict(case),
                    "source": "synthetic" if synthetic else "llama.cpp",
                    "label": label, "max_output": limit, "prompt_sha256": None,
                    "needle_start": None, "needle_tokens": None,
                    "expected": None, "exact": None, "error": None,
                    **dict.fromkeys(OBSERVATIONS),
                }
                try:
                    if builder is None:
                        builder = Builder(backend.tokenize, seed, trial)
                    prompt = builder.build(length, position)
                    row.update(expected=prompt.expected, prompt_sha256=prompt.digest,
                               needle_start=prompt.offset, needle_tokens=prompt.width)
                    if synthetic:
                        observation = backend.simulate(case, prompt.expected)
                    else:
                        observation = backend.complete(prompt.tokens, limit, seed)
                    row.update(observation)
                    row["exact"] = row["answer"].strip() == prompt.expected
                except (OSError, ValueError, ProtocolError, http.client.HTTPException) as exc:
                    row["error"] = f"{type(exc).__name__}: {exc}"
                row["outcome"] = classify(row)
                yield row


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(row):
    require(isinstance(row, dict) and type(row["schema"]) is int and row["schema"] == 1,
            "expected a schema 1 record")
    require({"expected", "needle_start", "needle_tokens", "prompt_sha256"} <= row.keys(),
            "missing prompt fields")
    for field in ("length", "trial", "seed", "position", "max_output"):
        require(count(row[field]) is not None, f"invalid {field}")
    require(row["position"] <= 100 and row["trial"] and row["length"] and row["max_output"],
            "invalid grid parameters")
    case = Case(row["seed"], row["trial"], row["length"], row["position"])
    require(row["case"] == case.key, "case ID disagrees with grid")
    require(row["source"] in ("synthetic", "llama.cpp"), "unknown source")
    require(isinstance(row["label"], str) and row["label"].strip(), "empty label")
    for field in COUNTS:
        require(row[field] is None or count(row[field]) is not None, f"invalid {field}")
    for field in METRICS:
        n = row[field]
        require(n is None or (type(n) in (int, float) and math.isfinite(n) and n >= 0),
                f"invalid {field}")
    if row["prompt_sha256"] is None:
        require(row["error"] is not None and row["expected"] is None
                and row["needle_start"] is None and row["needle_tokens"] is None,
                "incomplete prompt fields")
    else:
        require(isinstance(row["expected"], str) and re.fullmatch("[A-F0-9]{12}", row["expected"]),
                "invalid expected answer")
        require(isinstance(row["prompt_sha256"], str)
                and re.fullmatch("[0-9a-f]{64}", row["prompt_sha256"]), "invalid prompt hash")
        start, width = count(row["needle_start"]), count(row["needle_tokens"])
        require(start is not None and width and start + width <= row["length"],
                "invalid needle bounds")
    if row["error"] is None:
        require(isinstance(row["answer"], str), "invalid answer")
        require(row["exact"] is (row["answer"].strip() == row["expected"]), "invalid match")
        require(row["truncated"] is None or type(row["truncated"]) is bool,
                "invalid truncation flag")
        require(type(row["output_limited"]) is bool, "invalid output limit flag")
        require(row["elapsed_ms"] is not None and
                (row["ttft_ms"] is None or row["ttft_ms"] <= row["elapsed_ms"]),
                "invalid elapsed time")
        bases = ("simulated",) if row["source"] == "synthetic" else ("token_id", "content")
        if row["ttft_ms"] is None:
            require(row["ttft_basis"] is None, "missing first-token time")
        else:
            require(row["ttft_basis"] in bases, "invalid first-token source")
    else:
        require(isinstance(row["error"], str) and row["error"]
                and row["exact"] is None and all(row[k] is None for k in OBSERVATIONS),
                "invalid error record")
    require(row["outcome"] == classify(row), "outcome disagrees with evidence")


def load(path):
    rows = {}
    identity = None
    with open(path, encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            try:
                row = json.loads(line)
                validate(row)
                current = row["source"], row["label"]
                require(identity is None or identity == current, "mixed runs")
                identity = current
                require(row["case"] not in rows, "duplicate case")
                rows[row["case"]] = row
            except (KeyError, ValueError, TypeError, OverflowError) as exc:
                raise ValueError(f"{path} line {line_number}: {exc}") from exc
    require(rows, f"{path} contains no records")
    return rows
