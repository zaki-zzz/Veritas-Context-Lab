"""Paired FP32 follow-up. The first four controls remain a distinct stratum."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from .budget import check
from .cancel_audit import ROOT, SPECIAL, analyse, dump, load_inputs, report, unique, validate

NEW = tuple(i for i in range(1, 69) if i not in SPECIAL)


def paired(qwen, fp):
    result = {}
    for k in ("swaps", "changed"):
        cells = {"both": [], "quantized_only": [], "fp_only": [], "neither": []}
        for a, b in zip(qwen, fp):
            check(all(a[n] == b[n] for n in ("seed", "position", "index", "expected")),
                  "unpaired prompt")
            x, y = (bool(r["full"]["pairs"]["JS"][k]) for r in (a, b))
            cell = ("neither", "fp_only", "quantized_only", "both")[2*int(x)+int(y)]
            cells[cell].append(a["index"])
        result[k] = cells
    return result


def build(source=None, root=ROOT):
    prompts = load_inputs()
    raw = root / "precision.jsonl"

    def read(name):
        return [json.loads(line, object_pairs_hook=unique) for line in
                (root/name).read_bytes().splitlines()]

    if source:
        extra = [json.loads((source/"fp"/f"{i:02d}.json").read_bytes(),
                            object_pairs_hook=unique) for i in NEW]
    else:
        extra = read(raw.name)
    check(len(extra) == len(NEW), "expected 64 new controls")
    for i, r in zip(NEW, extra):
        validate(r, "fp", i, prompts[i-1])
    fp = sorted(read("fp.jsonl") + extra, key=lambda r: r["meta"]["index"])
    qwen = read("qwen.jsonl")
    check(len(qwen) == len(fp) == 68, "paired sample size")
    for i, (a, b) in enumerate(zip(qwen, fp), 1):
        for model, rec in (("qwen", a), ("fp", b)):
            validate(rec, model, i, prompts[i-1])
    full, rows = report(fp)
    addition, new_rows = report(extra)
    records = "".join(dump(r)+"\n" for r in extra)
    stats = dict(additional=addition, combined=full, paired=paired(list(map(analyse, qwen)), rows),
                 additional_sha256=sha256(records.encode()).hexdigest())
    outputs = {
        raw: records,
        root/"precision.json": json.dumps(stats, sort_keys=True, indent=2)+"\n",
        root/"precision.js": "trials.fp.push(..."+dump(new_rows)+");\n"
                             "trials.fp.sort((a,b) => a.index-b.index);\n",
    }
    for path, text in outputs.items():
        if source:
            path.write_bytes(text.encode())
        else:
            check(path.read_text(encoding="utf8") == text, f"stale {path.name}")
    return stats


def check_ubuntu(root=ROOT):
    """Compare the independently reported unedited pass with the Windows run."""
    host = json.loads((root/"ubuntu.json").read_bytes(), object_pairs_hook=unique)
    records = [json.loads(line, object_pairs_hook=unique)
               for line in (root/"smol.jsonl").read_bytes().splitlines()]
    summary, rows = report(records)
    env = records[0]["meta"]["env"]
    check(all(host[k] == env[k] for k in ("model", "ort", "numpy")) and
          host["threads"] == [5, 1] and host["passes"] == len(rows)*10 == 680,
          "host configuration")
    check(summary["ordered_full_sha256"] == host["ordered_full_sha256"], "host digest")
    js = summary["full"]["all"]["pairs"]["JS"]
    check((js["prompts"], js["swaps"], js["changed"]) ==
          (host["prompts_with_swap"], host["swaps"], host["changed"]), "host counts")
    observed = []
    for r in rows:
        ranks = r["full"]["ranks"]
        check(all(ranks[k].count(1) == 1 for k in "JS"), "expected unique top")
        observed.append([r["index"], len(r["full"]["pairs"]["JS"]["swaps"]),
                         ranks["J"].index(1), ranks["S"].index(1)])
    check(observed == host["rows"], "host rows")
    return host["passes"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", type=Path)
    result = build(parser.parse_args().collect)
    print("Matching original SmolLM2 passes", check_ubuntu())
    for group in ("additional", "combined"):
        print(group, result[group]["full"]["all"]["pairs"]["JS"])
