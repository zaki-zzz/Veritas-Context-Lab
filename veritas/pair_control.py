"""Post hoc check of question 5 in a fresh Qwen INT8 session."""
import argparse
from pathlib import Path

from .budget import check
from .cancel_run import digest, logp
from .pair_run import setup
from .pairing import schedules
from .words import dump, encode, inputs
from .words_run import cache_digest

INDEX = 5
SCHEDULES = (4, 28)


def rerun(root):
    import numpy as np
    env, _, tok, run = setup("qwen", root)
    row = inputs()[INDEX-1]
    a = row["qwen"]
    check(encode(tok, row) == a, "tokenization")
    x, state = run(a["prompt"] + a["common"], save=True)
    record = dict(env=env, index=INDEX, cache=cache_digest(state), prefix=digest(x[-1]),
                  reference=logp(x[-1], a["words"]), solo=[], runs=[])
    del x
    twins = {k: np.repeat(v, 2, axis=0) for k, v in state.items()}
    record["before"] = cache_digest(twins)
    for word in a["words"]:
        y, _ = run([word], past=state)
        record["solo"].append([logp(y[0], [a["newline"]])[0], digest(y[0])])
    record["cache_after"] = cache_digest(state)
    for reverse in (False, True):
        for k in SCHEDULES:
            entries = []
            for i, j in schedules()[k]:
                if reverse:
                    i, j = j, i
                y, _ = run([[a["words"][i]], [a["words"][j]]], past=twins, batched=True)
                entries.append([i, j, *[logp(v, [a["newline"]])[0] for v in y[:, 0]],
                                *map(digest, y[:, 0])])
            record["runs"].append(dict(schedule=k, reversed=reverse, pairs=entries))
    record["after"] = cache_digest(twins)
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_bytes((dump(rerun(args.root)) + "\n").encode())
