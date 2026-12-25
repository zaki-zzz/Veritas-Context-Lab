"""Paired first-decision probes. All inference is local, at batch size one."""
import argparse
import json
from pathlib import Path
import random

from .budget import FILES, rebuild, sha

SEED = 262525
FULL = 246
CUTS = (245, 244, 230)
ARTIFACTS = {
    "q": ("model_quantized.onnx", FILES["model_quantized.onnx"]),
    "fp": ("model.onnx", "373b18ccddcf62f765516663f957866ce8a63e885abd1d2878cc464c5f7e25d7"),
}
MODES = ("q-5", "q-1", "fp-5", "q-suffix", "fp-suffix")


def design(digests):
    rng = random.Random(SEED)
    keys = sorted(digests)
    rng.shuffle(keys)
    for i, key in enumerate(keys):
        order = [FULL, *CUTS]
        rng.shuffle(order)
        yield key, order, i % 10 == 0


def tails(tokens):
    ids = list(tokens)
    if len(ids) != FULL:
        raise ValueError("expected 246 tokens")
    variants = dict(same=ids, reverse=ids[:230]+ids[230:][::-1],
                    copy=ids[:230]+ids[100:116])
    if len({tuple(v) for v in variants.values()}) != 3:
        raise ValueError("suffix intervention had no effect")
    return variants


def score(session, tokens, first, position=245):
    """Return a single vocabulary vector with a fresh empty KV cache."""
    import numpy as np
    if len(tokens) != FULL or first not in (FULL, *CUTS) or not 0 <= position < FULL:
        raise ValueError("unexpected input length, cut or output position")
    if first != FULL and position < first:
        raise ValueError("requested output not available in the last call")
    keys = [x.name for x in session.get_inputs() if x.name.startswith("past_key_values.")]
    names = [x.name for x in session.get_outputs()]
    if len(keys) != 48 or len(names) != 49 or names[0] != "logits":
        raise ValueError("unexpected graph")
    feed = {k: np.zeros((1, 2, 0, 64), np.float32) for k in keys}
    start = 0
    for end in ([first, FULL] if first != FULL else [FULL]):
        feed.update(input_ids=np.asarray([tokens[start:end]], np.int64),
                    attention_mask=np.ones((1, end), np.int64),
                    position_ids=np.arange(start, end, dtype=np.int64)[None, :])
        outputs = dict(zip(names, session.run(None, feed)))
        if outputs["logits"].shape[:2] != (1, end-start):
            raise ValueError("unexpected output length")
        for k in keys:
            feed[k] = outputs["present."+k.split(".", 1)[1]]
            if feed[k].shape != (1, 2, end, 64):
                raise ValueError("unexpected cache shape")
        if end == FULL:
            vector = outputs["logits"][0, position-start].astype(np.float64)
            if not np.isfinite(vector).all():
                raise ValueError("non-finite output")
            return vector
        del outputs
        start = end


def compare(a, b):
    import numpy as np
    i, j = int(a.argmax()), int(b.argmax())
    return dict(changed=i != j, delta=float(np.max(np.abs(a-b))),
                margin=float(a[i]-np.partition(a, -2)[-2]), base=i, pick=j)


def collect(model, mode, out, limit=None):
    import onnxruntime as ort
    kind, condition = mode.split("-")
    suffix = condition == "suffix"
    threads = 5 if suffix else int(condition)
    file, digest = ARTIFACTS[kind]
    if sha(model/file) != digest:
        raise ValueError("model digest mismatch")
    _, prompts = rebuild(model)
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = threads
    opts.inter_op_num_threads = 1
    session = ort.InferenceSession(str(model/file), opts, providers=["CPUExecutionProvider"])
    meta = dict(model=digest, threads=threads, ort=ort.__version__)
    with out.open("x", encoding="utf8") as f:
        done = 0
        for key, order, repeat in design(prompts):
            tokens = prompts[key].tokens
            if suffix:
                if not repeat:
                    continue
                row = dict(sha=key, index=229, **meta)
                base = score(session, tokens, FULL, 229)
                for name, changed in tails(tokens).items():
                    row[name] = compare(base, score(session, changed, FULL, 229))
            else:
                values = {k: score(session, tokens, k) for k in order}
                pairs = {str(k): compare(values[FULL], values[k]) for k in CUTS}
                row = dict(prompt=key, order=order, comparisons=pairs, **meta)
                if repeat:
                    row["repeat"] = compare(values[FULL], score(session, tokens, FULL))
            print(json.dumps(row), file=f, flush=True)
            done += 1
            if limit is not None and done >= limit:
                break


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--model", type=Path, required=True)
    cli.add_argument("--mode", choices=MODES, required=True)
    cli.add_argument("--out", type=Path, required=True)
    cli.add_argument("--limit", type=int, help="quick local check only")
    args = cli.parse_args()
    if args.limit is not None and args.limit < 1:
        cli.error("--limit must be positive")
    collect(args.model, args.mode, args.out, args.limit)
