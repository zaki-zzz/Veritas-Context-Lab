"""Replay a fixed 4,095-token input at two slot sizes and two output limits."""
import argparse
from collections import Counter
import http.client
from itertools import product
import json
from pathlib import Path
import random
import socket

from .client import events
from .probes import Builder, code
from .study import SEEDS, WEIGHTS, now, server, sha, write_json

ROOT = Path(__file__).resolve().parents[1] / "results"
MODEL = "0.5B-Q4_K_M"
LENGTH = 4095
POSITIONS = (0, 50, 100)
SLOTS = (4096, 8192)
LIMITS = (1, 32)
ORDER = 501225
FIELDS = {"block", "seed", "position", "length", "capacity", "limit", "sha",
          "evaluated", "prompt_n", "cache_n", "predicted", "exact", "stop_type",
          "truncated", "first_group"}


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def design():
    rng = random.Random(ORDER)
    seeds = list(SEEDS)
    rng.shuffle(seeds)
    for i, seed in enumerate(seeds):
        for cap in SLOTS if i % 2 == 0 else SLOTS[::-1]:
            pairs = list(product(POSITIONS, LIMITS))
            rng.shuffle(pairs)
            yield seed, cap, pairs


def reference():
    source = ROOT / "primary" / "observations.jsonl"
    prompts = {}
    for line in source.read_text(encoding="utf8").splitlines():
        row = json.loads(line)
        if row["model"] == MODEL and row["capacity"] == 4096 and row["length"] == LENGTH:
            key = row["seed"], row["position"]
            check(key not in prompts, "duplicate primary prompt")
            prompts[key] = row["prompt_sha256"]
    check(set(prompts) == set(product(SEEDS, POSITIONS)), "missing primary prompt")
    return prompts


def records():
    for block, (seed, cap, pairs) in enumerate(design()):
        for pos, limit in pairs:
            yield dict(block=block, seed=seed, capacity=cap, position=pos,
                       length=LENGTH, limit=limit)


def request(client, probe, seed, limit):
    payload = dict(prompt=probe.tokens, stream=True, return_tokens=True,
                   n_predict=limit, temperature=0, seed=seed, cache_prompt=False,
                   stop=["\n"])
    conn = http.client.HTTPConnection(client.host, client.port, timeout=180)
    chunks, ids = [], []
    try:
        conn.request("POST", "/completion", json.dumps(payload, separators=(",", ":")).encode(),
                     {"Content-Type": "application/json"})
        with conn.getresponse() as response:
            check(response.status == 200, f"unexpected HTTP {response.status}")
            for text in events(response):
                if not text.strip():
                    continue
                if text.strip() == "[DONE]":
                    break
                msg = json.loads(text)
                check("error" not in msg, "server error")
                chunks.append(msg.get("content", ""))
                ids.extend(msg.get("tokens") or [])
                if msg.get("stop") is True:
                    answer = "".join(chunks)
                    native = {k: msg[k] for k in ("stop", "stop_type", "tokens_evaluated",
                                                  "tokens_predicted", "truncated")}
                    return dict(answer=answer, exact=answer.strip() == probe.expected,
                                expected=probe.expected, token_ids=ids, native=native,
                                sha=probe.digest, timings=msg["timings"], completed=now())
    finally:
        conn.close()
    raise ValueError("missing final event")


def public_row(raw, meta, prompts, groups):
    check(all(raw[k] == v for k, v in meta.items()), "unexpected condition")
    seed, pos = meta["seed"], meta["position"]
    check(raw["sha"] == prompts[seed, pos], "prompt mismatch")
    expected = code(seed, 1, "answer")
    check(raw["expected"] == expected, "wrong answer key")
    check(raw["exact"] is (raw["answer"].strip() == expected), "score mismatch")
    native, timing = raw["native"], raw["timings"]
    tokens = raw["token_ids"]
    check(native["stop"] is True and tokens and
          all(type(t) is int and t >= 0 for t in tokens), "missing tokens or stop")
    check(len(tokens) == native["tokens_predicted"] == timing["predicted_n"],
          "output token count mismatch")
    # Opaque equality labels within a matched prompt, never token IDs or text.
    labels = groups.setdefault((seed, pos), {})
    group = labels.setdefault(tokens[0], len(labels))
    return dict(**meta, sha=raw["sha"], exact=raw["exact"], first_group=group,
                truncated=native["truncated"], stop_type=native["stop_type"],
                evaluated=native["tokens_evaluated"], predicted=len(tokens),
                prompt_n=timing["prompt_n"], cache_n=timing["cache_n"])


def path_for(root, meta):
    return root / "{seed}-{capacity}-{position}-{limit}.json".format(**meta)


def redact(root):
    prompts, groups = reference(), {}
    rows = []
    for meta in records():
        raw = json.loads(path_for(root, meta).read_text(encoding="utf8"))
        rows.append(public_row(raw, meta, prompts, groups))
    return rows


def summarize(rows):
    prompts = reference()
    planned = list(records())
    check(len(rows) == len(planned) == 60, "incomplete matched study")
    stats = {}
    first = {}
    for row, meta in zip(rows, planned):
        check(set(row) == FIELDS, "unexpected export fields")
        check(all(type(row[k]) is int and row[k] == v for k, v in meta.items()),
              "unexpected order, duplicate or wrong condition")
        key = row["seed"], row["position"]
        check(row["sha"] == prompts[key], "prompt differs from primary")
        for k in ("evaluated", "predicted", "cache_n", "prompt_n", "first_group"):
            check(type(row[k]) is int and row[k] >= 0, "malformed count")
        check(row["evaluated"] == row["prompt_n"] == LENGTH and row["cache_n"] == 0,
              "unexpected input or cache count")
        check(1 <= row["predicted"] <= row["limit"], "invalid generation length")
        check(type(row["truncated"]) is bool and type(row["exact"]) is bool,
              "invalid flag or score")
        check(row["stop_type"] in ("limit", "word", "eos"), "unknown stop type")
        labels = first.setdefault(key, set())
        check(row["first_group"] <= len(labels), "invalid first token group")
        labels.add(row["first_group"])
        cell = stats.setdefault(f"{row['capacity']}/{row['limit']}", Counter())
        cell.update(n=1, flag=int(row["truncated"]), limited=int(row["stop_type"] == "limit"),
                    one=int(row["predicted"] == 1), exact=int(row["exact"]))
    return dict(cells=stats, same_first=sum(len(v) == 1 for v in first.values()),
                matched=len(first))


def run(binary, model, root):
    prompts = reference()
    check(sha(model) == WEIGHTS[MODEL], "expected the original Q4 weights")
    spec = dict(binary=sha(binary), weights=sha(model), order=ORDER, length=LENGTH,
                probes=list(records()), schema=1)
    path = root / "matched-design.json"
    if path.exists():
        check(json.loads(path.read_text()) == spec, "changed protocol or binary")
    else:
        check(not any(root.iterdir()), "choose an empty output directory")
        write_json(path, spec)
    for index, (seed, cap, _) in enumerate(design()):
        todo = [m for m in records() if m["block"] == index and not path_for(root, m).exists()]
        if not todo:
            continue
        with server(binary, model, cap, root / f"block-{index}.log") as (client, _):
            builder = Builder(client.tokenize, seed, 1)
            for meta in todo:
                if (root / "STOP").exists():
                    return
                probe = builder.build(LENGTH, meta["position"])
                check(probe.digest == prompts[seed, meta["position"]], "wrong submitted tokens")
                raw = request(client, probe, seed, meta["limit"])
                write_json(path_for(root, meta), {**raw, **meta})
    rows = redact(root)
    result = summarize(rows)
    write_json(root / "redacted.json", rows)
    print(json.dumps(result, indent=2))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--server", type=Path)
    cli.add_argument("--q4", type=Path)
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    if args.server is None and args.q4 is None and args.out is None:
        rows = json.loads((ROOT / "matched" / "observations.json").read_text())
        print(json.dumps(summarize(rows), indent=2))
        return
    if not all((args.server, args.q4, args.out)):
        cli.error("supply --server, --q4 and --out together")
    args.out.mkdir(parents=True, exist_ok=True)
    with socket.socket() as lock:
        from hashlib import sha256
        key = sha256(str(args.out.resolve()).encode()).hexdigest()[:4]
        lock.bind(("127.0.0.1", 24000 + int(key, 16) % 12000))
        lock.listen(1)
        run(args.server.resolve(), args.q4.resolve(), args.out)


if __name__ == "__main__":
    main()
