"""Try the frozen comparison rule on a second model with identical prompt text."""
import argparse
from hashlib import sha256
from pathlib import Path

from .budget import check, read, sha, write_json
from .holdout import prepare
from .prefill import decode_cached, LIMIT
from .probes import Prompt, digest

SOURCE = "HuggingFaceTB/SmolLM2-360M-Instruct"
REVISION = "a10cc1512eabd3dde888204e902eca88bddb4951"
FILES = {
    "model_quantized.onnx": "57987a3a24dc34ad2cb5e7e566840ccaece095e35a24ae4fc5b3086c7ddd6918",
    "tokenizer.json": "9ca9acddb6525a194ec8ac7a87f24fbba7232a9a15ffa1af0c1224fcd888e47c",
    "config.json": "224f72354f10d617a359cc82ad15a3c96e866b9b2ffadb81997eeea9e88e22ee",
}


def inputs(qwen, model):
    from tokenizers import Tokenizer
    for name, value in FILES.items():
        check(sha(model/name) == value, "unexpected "+name)
    tok = Tokenizer.from_file(str(model/"tokenizer.json")).compile()
    original, probes, spec = prepare(qwen)
    new, conditions = {}, []
    for condition in spec.pop("conditions"):
        q = probes[condition["sha"]]
        text = original.decode(q.tokens, skip_special_tokens=False)
        ids = tok.encode(text, add_special_tokens=False).ids
        check(text.isascii() and text.count(q.expected) == 1 and
              tok.decode(ids, skip_special_tokens=False) == text, "prompt round trip failed")
        check(len(ids) < 8192-LIMIT and ids[-1] == 42, "invalid input")
        key = digest(ids)
        new[key] = Prompt(ids, q.expected, None, None, key)
        length = len(ids)
        conditions.append(dict(source=condition["sha"], sha=key,
                               text_sha=sha256(text.encode("ascii")).hexdigest(),
                               target_width=len(tok.encode(q.expected, add_special_tokens=False).ids),
                               size=length, first=length-(condition["first"] == 245)))
    check(len(new) == len({r["text_sha"] for r in conditions}) == 120, "duplicate input")
    spec.update(source=SOURCE, revision=REVISION, files=FILES, conditions=conditions)
    return tok, new, spec


def validate(r, meta, tok, prompt):
    check(set(r) == set(meta) | {"cache_lengths", "token_ids", "decoded", "predicted",
                                "eos", "budget", "newline", "exact"}, "fields")
    check(all(r[k] == v for k, v in meta.items()) and digest(prompt.tokens) == r["sha"], "input")
    size = len(prompt.tokens)
    first = meta["first"]
    ids = r["token_ids"]
    check(1 <= len(ids) <= LIMIT and all(type(x) is int and 0 <= x < 49152 for x in ids), "ids")
    trace = ([first] if first < size else []) + list(range(size, size+len(ids)))
    check(trace == r["cache_lengths"], "invalid cache trace")
    for i, token in enumerate(ids, 1):
        eos = token == 2
        text = tok.decode(ids[:i-1 if eos else i], skip_special_tokens=False)
        newline = "\n" in text
        check((eos or newline or i == LIMIT) == (i == len(ids)), "stop position")
    exact = text.partition("\n")[0].strip() == prompt.expected
    check(r["eos"] is eos and r["budget"] is (len(ids) == LIMIT) and r["newline"] is newline
          and r["predicted"] == len(ids) and r["decoded"] == text and r["exact"] is exact,
          "result disagreement")


def collect(qwen, model, out):
    import onnxruntime as ort
    tok, prompts, setup = inputs(qwen, model)
    out.mkdir(exist_ok=True)
    config = out/"protocol.json"
    if config.exists():
        check(read(config) == setup, "configuration changed")
    else:
        check(not any(out.iterdir()), "new directory required")
        write_json(config, setup)
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 5
    opts.inter_op_num_threads = 1
    session = ort.InferenceSession(str(model/"model_quantized.onnx"), opts, providers=["CPUExecutionProvider"])
    check(session.get_providers() == ["CPUExecutionProvider"], "CPU only")
    for i, meta in enumerate(setup["conditions"]):
        if (out/"STOP").exists():
            return
        prompt = prompts[meta["sha"]]
        path = out/f"case-{i:03}.json"
        if path.exists():
            validate(read(path), meta, tok, prompt)
            continue
        r = decode_cached(session, tok, prompt, meta["first"], 32, 5, (2,))
        row = dict(meta, **r)
        validate(row, meta, tok, prompt)
        write_json(path, row)
        if i < 2 or (i+1) % 20 == 0:
            print(i+1, "of 240", flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("qwen", "model", "out"):
        cli.add_argument("--"+name, required=True, type=Path)
    args = cli.parse_args()
    collect(args.qwen, args.model, args.out)
