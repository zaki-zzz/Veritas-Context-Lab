"""Fixed-length follow-up with stratified 12-character target encodings."""
import argparse
from hashlib import sha256
from itertools import groupby, product
import json
from pathlib import Path
import random
import socket

from .matched import MODEL, check, request
from .probes import Builder, code, Prompt, digest
from .study import WEIGHTS, server, sha, write_json

SEEDS = tuple(range(1001, 1021))
WIDTHS = (8, 10, 12)
POSITIONS = (0, 50)
SLOTS = (256, 512)
LENGTH = 246
ORDER = 252612
LIMIT = 32
BINARY = "0fbfe1fb2105d3f107f1161128eeb7b600b9d0490279aed491da62d3773dd475"


def schedule():
    rng = random.Random(ORDER)
    seeds = list(SEEDS)
    rng.shuffle(seeds)
    for k in range(0, len(seeds), 5):
        for arm, cap in enumerate(SLOTS if k % 10 == 0 else SLOTS[::-1]):
            trials = list(product(seeds[k:k+5], POSITIONS, WIDTHS))
            rng.shuffle(trials)
            for seed, pos, width in trials:
                yield dict(block=2*(k//5)+arm, seed=seed, capacity=cap, width=width,
                           position=pos, length=LENGTH, limit=LIMIT)


def targets(tokenize, seed):
    """First candidate at each standalone width, independent of model responses."""
    found = {}
    for i in range(2048):
        value = code(seed, 1, "width", i)
        ids = tokenize(value, False)
        if len(ids) in WIDTHS and len(ids) not in found:
            found[len(ids)] = (i, value, ids)
        if len(found) == len(WIDTHS):
            return found
    raise ValueError("incomplete target strata")


def prompts(tokenize, seed):
    builder = Builder(tokenize, seed, 1)
    builder.extend(LENGTH)
    target = code(seed, 1, "target")
    choices = targets(tokenize, seed)
    needles = {w: tokenize(f"\nArchive {target} | access code {value}\n", False)
               for w, (_, value, _) in choices.items()}
    space = LENGTH - len(builder.header) - len(builder.question)
    common = space - max(map(len, needles.values()))
    check(common >= 100, "too little filler")
    for pos, width in product(POSITIONS, WIDTHS):
        index, value, ids = choices[width]
        start = (common * pos + 50) // 100
        needle = needles[width]
        tokens = (builder.header + builder.padding[:start] + needle
                  + builder.padding[start:space-len(needle)] + builder.question)
        check(len(tokens) == LENGTH, "bad length")
        probe = Prompt(tokens, value, len(builder.header)+start, len(needle), digest(tokens))
        yield (pos, width), (index, probe, ids)


def design(binary_hash):
    return dict(schema=1, model=MODEL, binary=binary_hash, weights=WEIGHTS[MODEL],
                order=ORDER, conditions=list(schedule()))


def collect(binary, weights, root):
    check(sha(weights) == WEIGHTS[MODEL], "unexpected model")
    spec = design(sha(binary))
    path = root / "design.json"
    if path.exists():
        check(json.loads(path.read_text()) == spec, "changed run")
    else:
        check(not any(root.iterdir()), "start with empty output folder")
        write_json(path, spec)
    for block, group in groupby(enumerate(schedule()), key=lambda x: x[1]["block"]):
        pending = []
        for i, meta in group:
            path = root / f"case-{i:03}.json"
            if path.exists():
                row = json.loads(path.read_text(encoding="utf8"))
                check(all(row[k] == v for k,v in meta.items()), "changed checkpoint")
            else:
                pending.append((path, meta))
        if not pending or (root / "STOP").exists():
            continue
        cap = pending[0][1]["capacity"]
        cache = {}
        with server(binary, weights, cap, root / f"block-{block}.log") as (client, _):
            for path, m in pending:
                if (root / "STOP").exists():
                    return
                seed = m["seed"]
                if seed not in cache:
                    cache[seed] = dict(prompts(client.tokenize, seed))
                index, probe, ids = cache[seed][m["position"], m["width"]]
                raw = request(client, probe, seed, LIMIT)
                write_json(path, dict(**m, **raw, index=index, offset=probe.offset,
                                      input_ids=probe.tokens, target_ids=ids))
        print(f"Finished block {block+1}/8", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("server", "q4", "out"):
        parser.add_argument("--"+arg, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with socket.socket() as lock:
        key = sha256(str(out).encode()).hexdigest()[:4]
        lock.bind(("127.0.0.1", 24000+int(key,16) % 12000))
        lock.listen(1)
        collect(args.server.resolve(), args.q4.resolve(), out)


if __name__ == "__main__":
    main()
