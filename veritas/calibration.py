"""Validate the pinned calibration inputs, then measure paired branches offline."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from .cohort import MANIFEST, SOURCE, digest, verify
from .pair_run import measure, setup
from .words import encode, metadata, dump
from .study import sha

LABELS = "ABCDEFGHIJ"
MANIFEST_SHA = "037310a130a584ebdd65981d8f4854cc4eb449f28ff33f7c949a979dddc99c9d"


def prompt(question, options):
    if len(options) != 10:
        raise ValueError("expected ten choices")
    return question + "\n" + "".join(f"{key}. {text}\n" for key,text in
                                   zip(LABELS, options)) + "Answer:"


def cohort(split="calibration"):
    if split not in ("calibration","evaluation"):
        raise ValueError("invalid split")
    text = MANIFEST.read_text(encoding="utf8")
    if digest(text) != MANIFEST_SHA:
        raise ValueError("manifest digest")
    verify(text)
    return [(int(fields[1]), fields[4]) for fields in
            (line.split("\t") for line in text.splitlines()[1:]) if fields[0] == split]


def inputs(path, tok, split="calibration"):
    if sha(path) != SOURCE:
        raise ValueError("source digest")
    import duckdb
    ids = cohort(split)
    with duckdb.connect() as db:
        rows = db.execute("SELECT question_id, question, options FROM read_parquet(?) "
                          "WHERE question_id IN (SELECT unnest(?))", [str(path), [q for q,_ in ids]]).fetchall()
    source = {q:(text,choices) for q,text,choices in rows}
    if len(source) != len(ids) or len(rows) != len(ids):
        raise ValueError("missing or repeated item")
    encoded = []
    for index,(q,expected) in enumerate(ids, 1):
        text, choices = source[q]
        observed = digest(json.dumps([q,text,choices],ensure_ascii=False,separators=(",",":")))
        if observed != expected:
            raise ValueError(f"source mismatch at {index}")
        row = dict(prompt=prompt(text,choices), shared="", choices=LABELS)
        try:
            tokens = encode(tok, row)
        except Exception as exc:
            raise ValueError(f"tokenization at {split} index {index} id {q}") from exc
        stamp = dict(index=index, qid=q, length=len(tokens["prompt"]), input=digest(dump(tokens)))
        encoded.append((stamp,tokens))
    return encoded


def preflight(source, root):
    from tokenizers import Tokenizer
    file = root/"tokenizer.json"
    if sha(file) != metadata("qwen")["tokenizer"]:
        raise ValueError("tokenizer mismatch")
    rows = inputs(source, Tokenizer.from_file(str(file)).compile())
    sizes = sorted(s["length"] for s,_ in rows)
    print(json.dumps(dict(count=len(rows), min=sizes[0], median=sizes[len(sizes)//2],
                          max=sizes[-1], token_digest=digest(dump([s for s,_ in rows])),
                          label_tokens=rows[0][1]["words"], lf=rows[0][1]["newline"])))


def collect(source, root, output, name):
    if output.exists():
        raise ValueError("use a new process directory")
    env, _, tok, run = setup(name, root)
    rows = inputs(source, tok)
    job = uuid4().hex
    output.mkdir(parents=True)
    plan = dict(env=env, process=job, split="calibration", manifest=MANIFEST_SHA,
                source=SOURCE, tokens=[s for s,_ in rows])
    (output/"plan.json").write_bytes((dump(plan)+"\n").encode())
    start = perf_counter()
    for stamp, tokens in rows:
        if (output/"STOP").exists():
            raise SystemExit("interrupted between items")
        i = stamp["index"]
        before = perf_counter()
        record = measure(run, tokens, dict(**stamp, process=job))
        record["elapsed_ms"] = round(1000*(perf_counter()-before))
        raw = (dump(record)+"\n").encode()
        temp = output/f"{i:04d}.tmp"
        temp.write_bytes(raw)
        temp.replace(temp.with_suffix(".json"))
        repeat = record["repeat"] == record["pairs"][0]
        cache = record["before"] == record["after"]
        print(name, i, stamp["length"], record["elapsed_ms"], round(perf_counter()-start,1),
              repeat, cache, flush=True)
        if not cache or not repeat:
            raise ValueError("drift in repeat or cache, inspect raw record")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--name", choices=("qwen","fp"))
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    if args.name is None and args.output is None:
        preflight(args.source, args.root)
    elif args.name and args.output:
        collect(**vars(args))
    else:
        p.error("use both --name and --output for collection")


if __name__ == "__main__":
    main()
