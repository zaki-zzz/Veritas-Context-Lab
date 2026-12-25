"""Paired slot headroom experiment. All inference and raw records stay local."""
import argparse
import itertools
import json
from pathlib import Path
import random
import socket

from .matched import MODEL, POSITIONS, check, request
from .probes import Builder
from .study import SEEDS, WEIGHTS, server, sha, write_json

GAPS = (1, 2, 4, 8, 10, 11, 12, 13, 16, 32)
SLOTS = (512, 1024)
ORDER = 251260
LIMIT = 32


def schedule():
    rng = random.Random(ORDER)
    seeds = list(SEEDS)
    rng.shuffle(seeds)
    for i, seed in enumerate(seeds):
        for j, capacity in enumerate(SLOTS if i % 2 == 0 else SLOTS[::-1]):
            cases = list(itertools.product(GAPS, POSITIONS))
            rng.shuffle(cases)
            for gap, position in cases:
                yield dict(block=2*i+j, seed=seed, capacity=capacity, gap=gap,
                           length=SLOTS[0]-gap, position=position, limit=LIMIT)


def collect(binary, model, root):
    weights = sha(model)
    check(weights == WEIGHTS[MODEL], "wrong model")
    spec = dict(schema=1, model=MODEL, weights=weights, binary=sha(binary),
                order=ORDER, conditions=list(schedule()))
    design = root / "design.json"
    if design.exists():
        check(json.loads(design.read_text()) == spec, "configuration changed")
    else:
        check(not any(root.iterdir()), "start in an empty directory")
        write_json(design, spec)
    for block, group in itertools.groupby(enumerate(schedule()), key=lambda x: x[1]["block"]):
        todo = []
        for i, meta in group:
            path = root / f"case-{i:03}.json"
            if not path.exists():
                todo.append((path, meta))
            else:
                saved = json.loads(path.read_text())
                check(all(saved[k] == v for k, v in meta.items()), "wrong checkpoint")
        if not todo:
            continue
        cap = todo[0][1]["capacity"]
        with server(binary, model, cap, root / f"block-{block}.log") as (client, _):
            builder = Builder(client.tokenize, todo[0][1]["seed"], 1)
            for path, meta in todo:
                if (root / "STOP").exists():
                    return
                probe = builder.build(meta["length"], meta["position"])
                raw = request(client, probe, meta["seed"], LIMIT)
                write_json(path, dict(**meta, **raw))
        print(f"Block {block+1}/10 finished", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("server", "q4", "out"):
        parser.add_argument("--"+arg, type=Path, required=True)
    args = parser.parse_args()
    root = args.out.resolve()
    root.mkdir(parents=True, exist_ok=True)
    from hashlib import sha256
    with socket.socket() as lock:
        key = sha256(str(root).encode()).hexdigest()[:4]
        lock.bind(("127.0.0.1", 24000 + int(key, 16) % 12000))
        lock.listen(1)
        collect(args.server.resolve(), args.q4.resolve(), root)


if __name__ == "__main__":
    main()
