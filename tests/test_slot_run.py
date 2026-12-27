"""Exercise the actual pair loop without a model or a NumPy installation."""
from hashlib import sha256
from itertools import combinations
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from veritas import pair_run, slot_run
from veritas.calibration_audit import validate_one


TOKENS = dict(prompt=[31, 32], common=[33], words=list(range(10, 20)), newline=20)
JOB = "f" * 32


def digest(obj):
    return sha256(repr(obj).encode("ascii")).hexdigest()


class Rows(tuple):
    """Two scalar rows stand in for unique logits at the single decode step."""

    def __getitem__(self, key):
        if key == (slice(None), 0):
            return list(self)
        value = super().__getitem__(key)
        return Rows(value) if isinstance(key, slice) else value


class SlotRun(unittest.TestCase):
    def setUp(self):
        fake = SimpleNamespace(isfinite=lambda x: SimpleNamespace(all=lambda: True),
                               repeat=lambda t, n, axis: t*n)
        self.enter(patch.dict(sys.modules, {"numpy": fake}))
        self.enter(patch.object(pair_run, "cache_digest", digest))
        self.enter(patch.object(pair_run, "digest", digest))
        self.enter(patch.object(pair_run, "logp",
                                lambda v, ids: [-5.0]*10 if v == "prefix" else [-float(v)]))
        self.calls = []
        self.pasts = []
        self.clock = 0
        self.enter(patch.object(slot_run, "perf_counter_ns", side_effect=lambda: self.clock))

    def enter(self, context):
        context.start()
        self.addCleanup(context.stop)

    def decode(self, ids, *, past=None, batched=False, save=False):
        if save:
            self.assertFalse(batched)
            self.assertIsNone(past)
            self.assertEqual(ids, [31, 32, 33])
            self.calls.append("prefill")
            self.clock += 500_000_000
            return ["prefix"], {"k": (7,)}
        self.assertTrue(batched)
        self.assertEqual(past, {"k": (7,7)})
        self.pasts.append(past)
        a,b = (x[0] for x in ids)
        self.calls.append((a,b))
        self.clock += (1 if a < b else 2) * 1_000_000
        # Encode both the token identity and its physical position.
        return Rows([a*10,b*10+1]), {}

    def collect(self, index):
        stamp = dict(index=index, input="1"*64, length=3, qid=300)
        result = slot_run.measure(self.decode, TOKENS, dict(stamp, process=JOB))
        order = list(combinations(range(10), 2))
        if index % 2 == 0:
            order.reverse()
        expected = ["prefill"]
        for reverse in ((False,True) if index % 2 else (True,False)):
            block = result["reverse" if reverse else "forward"]
            validate_one(block, stamp, JOB)
            self.assertEqual(block["elapsed_ms"], 92 if reverse else 46)
            edges = []
            for i,j in order:
                a,b = TOKENS["words"][i], TOKENS["words"][j]
                x,y = 10*a+int(reverse), 10*b+int(not reverse)
                edges.append([i,j,-float(x),-float(y),digest(x),digest(y)])
                expected.append((b,a) if reverse else (a,b))
            expected.append(expected[-45])
            self.assertEqual(block["pairs"], edges)
            self.assertEqual(block["repeat"], edges[0])
        self.assertEqual(len(self.calls), 93)
        self.assertEqual(self.calls, expected)
        for start in (0, 46):
            self.assertTrue(all(p is self.pasts[start] for p in self.pasts[start:start+46]))
        for k in ("prefix", "cache", "before", "after", "reference"):
            self.assertEqual(result["forward"][k], result["reverse"][k])

    def test_forward_then_reverse(self):
        self.collect(1)

    def test_reverse_then_forward(self):
        self.collect(2)

    def test_shared_cache_digest_must_match(self):
        original = pair_run.decode_pairs
        cached = []

        def changed(*args):
            cached.append(args[3])
            row = original(*args)
            if len(cached) == 2:
                row["cache"] = "0"*64
            return row

        with patch.object(pair_run, "decode_pairs", side_effect=changed):
            with self.assertRaisesRegex(ValueError, "shared prefill mismatch"):
                slot_run.measure(self.decode, TOKENS, dict(index=1, process=JOB))
        self.assertIs(cached[0], cached[1])

    def test_incomplete_block(self):
        with patch.object(pair_run, "decode_pairs", return_value={}):
            with self.assertRaisesRegex(ValueError, "call count"):
                slot_run.measure(self.decode, TOKENS, dict(index=2, process=JOB))


if __name__ == "__main__":
    unittest.main()
