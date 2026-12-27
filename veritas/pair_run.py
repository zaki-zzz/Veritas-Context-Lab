"""Measure all two-row word branches. See results/replay/PAIRING-PLAN.md."""
import argparse
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import time

from .budget import check, sha
from .cancel_run import digest, logp
from .words import NAMES, dump, encode, inputs, metadata
from .words_run import cache_digest, runner


def measure(run, row, meta):
    prefix = row["prompt"] + row["common"]
    return decode_pairs(run, row, meta, run(prefix, save=True))


def decode_pairs(decode, row, meta, cached, *, adjacent=False):
    import numpy as np
    x, state = cached
    del cached
    check(np.isfinite(x[-1]).all(), "prefix logits")
    twins = {k: np.repeat(t, 2, axis=0) for k, t in state.items()}
    record = dict(meta=meta, cache=cache_digest(state), prefix=digest(x[-1]),
                  reference=logp(x[-1], row["words"]), before=cache_digest(twins))
    del x, state

    def edge(i, j):
        ids = [[row["words"][i]], [row["words"][j]]]
        out, _ = decode(ids, past=twins, batched=True)
        check(np.isfinite(out).all(), "paired logits")
        return [i, j, *[logp(v, [row["newline"]])[0] for v in out[:, 0]],
                *map(digest, out[:, 0])]

    order = list(combinations(range(10), 2))
    if adjacent:
        order = [(i, i+1) for i in range(0, 10, 2)]
    if meta["index"] % 2 == 0:
        order.reverse()
    record["pairs"] = [edge(*key) for key in order]
    record["repeat"] = edge(*order[0])
    record["after"] = cache_digest(twins)
    return record


def setup(name, root, *, precision=False):
    import numpy as np
    import onnxruntime as ort
    import tokenizers
    env = metadata(name)
    m = "qwen" if name == "fp" else name
    path = root / ("model.onnx" if name == "fp" else "model_quantized.onnx")
    tokpath = root / "tokenizer.json"
    check(sha(path) == env["model"] and sha(tokpath) == env["tokenizer"], "export")
    check((np.__version__, ort.__version__, tokenizers.__version__) ==
          (env["numpy"], env["ort"], env["tokenizers"]), "environment")
    tok = tokenizers.Tokenizer.from_file(str(tokpath)).compile()
    if precision:
        check(name == "qwen" and precision is True, "precision study export")
        return env, m, tok, runner(m, path, x64_precision=True)
    return env, m, tok, runner(m, path)


def collect(name, root, output, indices):
    env, m, tok, run = setup(name, root)
    folder = output / name
    folder.mkdir(exist_ok=True, parents=True)
    start = time.monotonic()
    for index, row in enumerate(inputs(), 1):
        if (output / "STOP").exists():
            return
        if indices and index not in indices:
            continue
        a = row[m]
        check(encode(tok, row) == a, "token drift")
        meta = dict(env=env, index=index, input=sha256(dump(row).encode()).hexdigest())
        dest = folder / f"{index:02d}.json"
        if dest.exists():
            check(json.loads(dest.read_bytes())["meta"] == meta, "previous experiment")
            continue
        record = measure(run, a, meta)
        tmp = dest.with_suffix(".tmp")
        tmp.write_bytes((dump(record) + "\n").encode())
        tmp.replace(dest)
        print(name, index, round(time.monotonic() - start, 2),
              record["repeat"] == record["pairs"][0], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--name", required=True, choices=NAMES)
    p.add_argument("--root", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--indices", type=int, choices=range(1, 81), nargs="+", metavar="N")
    collect(**vars(p.parse_args()))
