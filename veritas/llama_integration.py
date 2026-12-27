"""Check one pinned Llama 3.2 3B ONNX export on two calibration lengths."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from time import perf_counter_ns
from uuid import uuid4
import re

from .calibration import cohort, inputs
from .calibration_audit import outcome, require, validate_one
from .cohort import digest
from .pair_audit import read
from .words import dump

MODEL = "https://huggingface.co/onnx-community/Llama-3.2-3B-Instruct-ONNX"
COMMIT = "20a709c49b57c1bbd761a54344a8b5eb5ad8939c"
FILES = {
    "model_int8.onnx": "8d7eca2a81ac0e6e5fd06e0659848ecf03fa13820c12aa9979e156c33c9727a5",
    "tokenizer.json": "3a223ade375cc1d13b04e897ce1d36a04f50140e1ba3d107021ea68d4b5e614c",
    "config.json": "93104420bd10292f1db7f2a0d940f431d760096b46bfa5de64cd6efa613a9e5c",
}


WEIGHTS = "577825466bf6f8ed2bc8ff8ba9f7341e6d81cecf6e4256a10afacf3b50197872"
ROOT = Path(__file__).resolve().parents[1] / "evidence"
INPUTS = ROOT / "llama-inputs.json"
CAL = "5fbece952b1921f61f132e9cf5315e2c19525c994673c68c1ecf8b2bfff1737f"
EVAL = "70cdd292d479f27794495a3cbdebc1baa060467a0500b13b7a40a67e9a2ebdc0"


def boundaries(rows):
    """Use the first occurrence of each extreme. No score-based selection."""
    return [op(rows, key=lambda row: row["length"]) for op in (min, max)]


def validate_inputs(rows):
    require(set(rows) == {"calibration", "evaluation"}, "unexpected splits")
    for split, value in (("calibration", CAL), ("evaluation", EVAL)):
        require(digest(dump(rows[split])) == value, "input digest")
        require([s["qid"] for s in rows[split]] == [q for q, _ in cohort(split)], "input order")
    return boundaries(rows["calibration"])


def frozen_inputs():
    return validate_inputs(read(INPUTS.read_bytes()))


def check_layout(inputs, outputs, config):
    fields = dict(model_type="llama", architectures=["LlamaForCausalLM"],
                  num_key_value_heads=8, num_hidden_layers=28, head_dim=128,
                  vocab_size=128256, hidden_size=3072, num_attention_heads=24,
                  use_cache=True)
    if type(config) is not dict or any(type(config.get(k)) is not type(v) or config[k] != v
                                      for k, v in fields.items()):
        raise ValueError("unexpected model configuration")
    b, seq, past, total = ("batch_size", "sequence_length",
                           "past_sequence_length", "past_sequence_length + 1")
    ins = [["input_ids", 7, [b, seq]], ["attention_mask", 7, [b, total]],
           ["position_ids", 7, [b, seq]]]
    outs = [["logits", 1, [b, seq, 128256]]]
    for i in range(28):
        for kind in ("key", "value"):
            ins.append([f"past_key_values.{i}.{kind}", 1, [b, 8, past, 128]])
            outs.append([f"present.{i}.{kind}", 1, [b, 8, total, 128]])
    try:
        same = (json.dumps(inputs) == json.dumps(ins) and json.dumps(outputs) == json.dumps(outs))
    except (TypeError, ValueError) as exc:
        raise ValueError("invalid graph metadata") from exc
    if not same:
        raise ValueError("unexpected KV layout, input or output")
    return 8, 28, 128, 128256


def preflight(directory, source):
    import onnx
    import tokenizers
    from .calibration import MANIFEST_SHA
    from .cohort import SOURCE
    if (onnx.__version__, tokenizers.__version__) != ("1.24.0", "1.0.1"):
        raise ValueError("unexpected ONNX or tokenizer version")
    blobs = {}
    for name, expected in FILES.items():
        with (directory / name).open("rb") as stream:
            raw = stream.read(12_000_000)
        if sha256(raw).hexdigest() != expected:
            raise ValueError(name)
        blobs[name] = raw
    model = onnx.load_model_from_string(blobs["model_int8.onnx"])
    config = json.loads(blobs["config.json"])

    def layout(tensors):
        return [[p.name, p.type.tensor_type.elem_type,
                 [v.dim_value or v.dim_param for v in p.type.tensor_type.shape.dim]]
                for p in tensors]

    info = check_layout(layout(model.graph.input), layout(model.graph.output), config)
    external = [dict((s.key, s.value) for s in t.external_data)
                for t in model.graph.initializer if t.external_data]
    expected_size = 3213275136
    if len(external) != 254 or not all(
            f["location"] == "model_int8.onnx_data"
            and 0 <= int(f["offset"]) < int(f["offset"]) + int(f["length"]) <= expected_size
            for f in external):
        raise ValueError("external references")
    operators = Counter(n.op_type for n in model.graph.node)
    tok = tokenizers.Tokenizer.from_str(blobs["tokenizer.json"].decode()).compile()
    splits = {}
    for split in ("calibration", "evaluation"):
        stamps = [s for s, _ in inputs(source, tok, split)]
        sizes = [s["length"] for s in stamps]
        splits[split] = dict(items=len(sizes), low=min(sizes), median=median(sizes),
                             high=max(sizes), sha256=digest(dump(stamps)))
    return dict(url=MODEL + "/tree/" + COMMIT, files=FILES,
                kv_heads_layers_width_vocab=list(info),
                DynamicQuantizeLinear=operators["DynamicQuantizeLinear"],
                MatMulInteger=operators["MatMulInteger"],
                external_tensors=len(external), external_bytes_expected=expected_size,
                external_data_read=False, model_calls=0,
                source=SOURCE, manifest=MANIFEST_SHA, splits=splits)


def verify(data):
    from proof_case import matchings, round_robin

    require(set(data) == {"graph", "weights", "process", "runtime", "records"}, "smoke schema")
    require(dump(data["graph"]) == dump(read((ROOT / "llama-layout.json").read_bytes())),
            "graph preflight")
    require(data["weights"] == WEIGHTS and data["runtime"] == ["1.32.0", "2.5.5"], "environment")
    job = data["process"]
    require(type(job) is str and re.fullmatch("[0-9a-f]{32}", job), "process ID")
    records = data["records"]
    require(len(records) == 2, "expected a short and a long record")
    schedules = list(matchings(range(10)))
    require(len(set(schedules)) == 945, "matching count")
    wheel = round_robin(list(range(10)))
    checks = []
    for stamp, row in zip(frozen_inputs(), records):
        validate_one(row, stamp, job)
        result = outcome(row, schedules, wheel)
        checks.append(dict(index=stamp["index"], length=stamp["length"],
                           target=result["target"], worst=str(result["worst"]),
                           margin_checks=len(schedules)))
    return checks


def prepare(root, source, *, x64_precision=False):
    import numpy
    import onnxruntime
    from tokenizers import Tokenizer
    from .study import sha
    from .words_run import runner

    graph = preflight(root, source)
    require(dump(graph) == dump(read((ROOT / "llama-layout.json").read_bytes())), "graph preflight")
    runtime = [onnxruntime.__version__, numpy.__version__]
    require(runtime == ["1.32.0", "2.5.5"], "runtime")
    weights = root / "model_int8.onnx_data"
    require(weights.stat().st_size == 3213275136 and sha(weights) == WEIGHTS, "weights")
    tok = Tokenizer.from_file(str(root / "tokenizer.json")).compile()
    rows = inputs(source, tok)
    return graph, runtime, rows, runner("llama3b", root / "model_int8.onnx",
                                        x64_precision=x64_precision)


def run(root, source):
    from .pair_run import measure
    graph, runtime, rows, decode = prepare(root, source)
    job = uuid4().hex
    records = []
    for stamp in frozen_inputs():
        observed, tokens = rows[stamp["index"] - 1]
        require(observed == stamp, "input selection")
        start = perf_counter_ns()
        record = measure(decode, tokens, dict(**stamp, process=job))
        record["elapsed_ms"] = round((perf_counter_ns() - start) / 1e6)
        validate_one(record, stamp, job)
        records.append(record)
    return dict(graph=graph, process=job, weights=WEIGHTS, runtime=runtime, records=records)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_mutually_exclusive_group(required=True)
    modes.add_argument("--root", type=Path)
    modes.add_argument("--verify", type=Path)
    cli.add_argument("--source", type=Path)
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    if args.verify:
        if args.output or args.source:
            cli.error("offline verification only takes a receipt")
        checks = verify(read(args.verify.read_bytes()))
    else:
        if not args.source or not args.output or args.output.exists():
            cli.error("provide --source and a fresh --output path")
        result = run(args.root, args.source)
        checks = verify(result)
        with args.output.open("xb") as out:
            out.write((dump(result) + "\n").encode())
    print(json.dumps(checks, sort_keys=True))


if __name__ == "__main__":
    main()
