"""Probe dependence on the last 16 input IDs in the second export."""
import argparse
import json
from pathlib import Path

from .budget import check, read, sha
from .family import inputs
from .family_audit import BASE
from .scale_graph import BOUND

PROBE = "c76e826af7c947d35dc088500489fde8186d606b842b955d7bdbac161033a517"


def build(model, probe):
    from .scale_graph import rewrite_smol
    graph = rewrite_smol(model/"model_quantized.onnx")
    with probe.open("xb") as f:
        f.write(graph.SerializeToString(deterministic=True))
    check(sha(probe) == PROBE, "unexpected graph digest")


def collect(qwen, model, probe, out):
    import numpy as np
    import onnxruntime as ort
    from .boundary_probe import compare
    _, prompts, setup = inputs(qwen, model)
    setup.pop("conditions")
    check(setup == read(BASE/"setup.json") and sha(probe) == PROBE, "protocol mismatch")
    options = ort.SessionOptions()
    options.intra_op_num_threads = 5
    options.inter_op_num_threads = 1

    def load(path):
        return ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])

    original = load(model/"model_quantized.onnx")
    edited = load(probe)

    def score(ids, bound):
        n = len(ids)
        s = original if bound is None else edited
        feed = {k.name: np.zeros((1, 5, 0, 64), np.float32)
                for k in s.get_inputs() if k.name.startswith("past_key_values.")}
        check(len(feed) == 64, "unexpected cache")
        feed.update(input_ids=np.array([ids], np.int64), attention_mask=np.ones((1, n), np.int64),
                    position_ids=np.arange(n, dtype=np.int64)[None, :])
        if bound is not None:
            feed[BOUND] = np.array([bound], dtype=np.int64)
        logits, = s.run(["logits"], feed)
        check(logits.shape == (1, n, 49152), "logit shape")
        v = logits[0, n-17].copy()
        check(np.isfinite(v).all(), "nonfinite scores")
        return v

    with out.open("x", encoding="ascii", newline="\n") as f:
        for i, row in enumerate(read(BASE/"pairs.json")):
            ids = prompts[row["sha"]].tokens
            n = len(ids)
            alt = ids[:-16]+ids[:16]
            check(len(alt) == n == row["size"] and ids != alt, "bad suffix")
            bounds = [("original", None), ("full", n), ("prefix", n-16)]
            values = {k: (score(ids, b), score(alt, b)) for k, b in (bounds[::-1] if i%2 else bounds)}
            result = {k: compare(*v) for k, v in values.items()}
            result["control"] = [compare(a, b) for a, b in zip(values["original"], values["full"])]
            result["shift"] = compare(values["full"][0], values["prefix"][0])
            f.write(json.dumps(dict(sha=row["sha"], **result), separators=(",", ":"))+"\n")
            f.flush()
            if i < 2 or (i+1)%10 == 0:
                print(i+1, {k: result[k]["delta"] for k in values}, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("model", "probe", "qwen", "out"):
        cli.add_argument("--"+name, type=Path, required=name in ("model", "probe"))
    args = cli.parse_args()
    if args.qwen and args.out:
        collect(**vars(args))
    elif not args.qwen and not args.out:
        build(args.model, args.probe)
    else:
        cli.error("supply --qwen and --out together")
