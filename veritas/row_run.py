"""Post hoc row-local intervention on Qwen question 5. Use the original prefix."""
import argparse
from hashlib import sha256
from pathlib import Path

from .budget import check, sha
from .pair_control import INDEX
from .pair_run import decode_pairs, setup
from .words import dump, encode, inputs
from .words_run import runner

GRAPH = "1583cb24177770023738b7fdc38f35763820716a6bb6d39a380976c802db2af4"


def isolate(root, graph, index=INDEX):
    check(sha(graph) == GRAPH, "edited graph")
    env, _, tok, run = setup("qwen", root)
    row = inputs()[index-1]
    a = row["qwen"]
    check(encode(tok, row) == a, "tokenization")
    meta = dict(env=env, index=index, input=sha256(dump(row).encode()).hexdigest(),
                decoder=GRAPH)
    # Release the prefix runtime before loading the larger batch-two graph.
    cached = run(a["prompt"] + a["common"], save=True)
    del run
    return decode_pairs(runner("qwen", graph), a, meta, cached)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("graph", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    args.output.write_bytes((dump(isolate(args.root, args.graph)) + "\n").encode())
