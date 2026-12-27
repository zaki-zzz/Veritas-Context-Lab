"""Collect both physical row orders for each edge from one shared prefill."""
from time import perf_counter_ns

from . import pair_run
from .calibration_audit import validate_one


def measure(decode, tokens, meta):
    """Return two validated blocks, each indexed by the original candidate IDs."""
    stamp = dict(meta)
    job = stamp.pop("process")
    index = stamp["index"]
    if type(index) is not int or index < 1:
        raise ValueError("item index")
    cached = decode(tokens["prompt"] + tokens["common"], save=True)

    def block(reverse):
        calls = 0

        def oriented(ids, *, past, batched):
            nonlocal calls
            calls += 1
            logits, state = decode(ids[::-1] if reverse else ids, past=past, batched=batched)
            # Restore token ownership before decode_pairs scores or hashes either row.
            return (logits[::-1] if reverse else logits), state

        start = perf_counter_ns()
        row = pair_run.decode_pairs(oriented, tokens, dict(meta), cached)
        row["elapsed_ms"] = max(1, (perf_counter_ns() - start) // 1_000_000)
        if calls != 46:
            raise ValueError("unexpected pair call count")
        validate_one(row, stamp, job)
        return row

    if index % 2:
        forward, reverse = block(False), block(True)
    else:
        reverse, forward = block(True), block(False)
    for key in ("prefix", "cache", "before", "reference"):
        if forward[key] != reverse[key]:
            raise ValueError("shared prefill mismatch: " + key)
    return {"forward": forward, "reverse": reverse}
