"""Rebuild cancellation diagnostics from JSONL with Python's standard library."""
import argparse
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
import json
import math
from pathlib import Path
import re

from . import budget, family
from .boundary_probe import ARTIFACTS
from .budget import check
from .equal_audit import CASES, ROOT as EQUAL
from .family_window import PROBE
from .scale_probe import PROBE_SHA

ROOT = EQUAL.parent / "cancel"
MODELS = ("qwen", "smol", "fp")
SPECIAL = (1, 2, 67, 68)
PAIRS = list(combinations(range(10), 2))
EPS = Fraction(1, 10**6)
INPUT = "225181a6a5b2d2a63d1153bcee4bfb61c3801f155846e3d1aceeaa6c2b99e443"


def unique(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), "duplicate key")
    return obj


def dump(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":"))


def load_inputs():
    raw = (EQUAL / "inputs.jsonl").read_bytes().replace(b"\r\n", b"\n")
    check(sha256(raw).hexdigest() == INPUT, "changed prompts")
    rows = [json.loads(line, object_pairs_hook=unique) for line in raw.splitlines()]
    check([(r["seed"], r["expected"], r["position"]) for r in rows] == CASES,
          "wrong order")
    return rows


def indices(m):
    return SPECIAL if m == "fp" else tuple(range(1, len(CASES)+1))


def metadata(m, i, row):
    smol = m == "smol"
    item = row["smol" if smol else "qwen"]
    files = family.FILES if smol else budget.FILES
    model = ARTIFACTS["fp"][1] if m == "fp" else files["model_quantized.onnx"]
    probe = None if m == "fp" else PROBE if smol else PROBE_SHA
    env = dict(name=m, model=model, probe=probe, ort="1.32.0", numpy="2.5.5",
               tokenizers="1.0.1", threads=5, provider="CPUExecutionProvider")
    offset = 32 if smol else 15
    digits = list(range(offset, offset+10))
    check(item["L"][11:] == [digits[int(row["expected"][-1])], 198], "targets")
    return dict(index=i, env=env, seed=row["seed"], position=row["position"],
                expected=row["expected"], prompt_sha=item["sha"], n=len(item["tokens"])+12,
                common=item["L"][:11], digits=digits, newline=198)


def probabilities(values, n):
    check(type(values) is list and len(values) == n and
          all(type(p) is float and math.isfinite(p) and p <= 0 for p in values),
          "log probabilities")


def digest(value):
    check(isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value), "digest")


def validate(record, m, i, row):
    check(set(record) == {"meta", "reference", "reference_sha", "options"} and
          dump(record["meta"]) == dump(metadata(m, i, row)), "metadata")
    digest(record["reference_sha"])
    probabilities(record["reference"], 10)
    check(math.fsum(map(math.exp, record["reference"])) <= 1 + 1e-12, "digit mass")
    choices = record["options"]
    check(set(choices) == set("0123456789"), "ten choices")
    arms = {"full"} if m == "fp" else {"full", "limited"}
    sham = m != "fp" and i in SPECIAL
    seen = {}
    for opt in choices.values():
        check(set(opt) == (arms | {"sham"} if sham else arms), "arms")
        if sham:
            digest(opt["sham"])
        for arm in arms:
            data = opt[arm]
            check(set(data) == {"logp", "shared", "digit", "all"}, "score fields")
            probabilities(data["logp"], 13)
            for key in ("shared", "digit", "all"):
                digest(data[key])
            prefix = data["logp"][:11]
            check(seen.setdefault(data["shared"], prefix) == prefix, "same rows, different scores")


def ranking(scores):
    return [1 + sum(y > x for y in scores) for x in scores]


def compare(a, b, truth):
    swaps, robust, ties_a, ties_b = [], 0, 0, 0
    for i, j in PAIRS:
        x, y = a[i]-a[j], b[i]-b[j]
        ties_a += x == 0
        ties_b += y == 0
        if x*y < 0:
            swaps.append([i, j])
            robust += min(abs(x), abs(y)) > EPS
    winners = [[i for i, v in enumerate(s) if v == max(s)] for s in (a, b)]
    won = [w == [truth] for w in winners]
    return dict(swaps=swaps, robust=robust, ties=[ties_a, ties_b],
                changed=winners[0] != winners[1], gained=won[1] and not won[0],
                lost=won[0] and not won[1])


def path_diagnostics(p, reference):
    """Exploratory only. Re-score without changing a single forward pass."""
    cuts = [[sum(x[k:]) for x in p] for k in range(12)]
    tops = [[i for i, s in enumerate(scores) if s == max(scores)] for scores in cuts]
    steps = sum(x != y for x, y in zip(tops, tops[1:]))
    best, second = sorted(cuts[-1], reverse=True)[:2]
    common = [sum(x[:11]) for x in p]
    drift = max(abs(x[11]-Fraction(ref)) for x, ref in zip(p, reference))
    return dict(tops=tops, steps=steps, hidden=steps > 0 and tops[0] == tops[-1],
                gap=float(best-second), certified=best-second > max(common)-min(common),
                digit_drift=float(drift))


def analyse(record):
    meta = record["meta"]
    truth = int(meta["expected"][-1])
    opts = [record["options"][str(i)] for i in range(10)]
    out = dict(index=meta["index"], seed=meta["seed"], position=meta["position"],
               expected=meta["expected"], truth=truth)
    if "sham" in opts[0]:
        out["sham_mismatch"] = [i for i, o in enumerate(opts) if o["sham"] != o["full"]["all"]]
    for arm in ("full", "limited"):
        if arm not in opts[0]:
            continue
        rows = [o[arm] for o in opts]
        p = [list(map(Fraction, r["logp"])) for r in rows]
        # Rank exact sums of recorded binary64 observations, before display rounding.
        c = [sum(x[:11]) for x in p]
        scores = dict(J=[sum(x) for x in p], S=[sum(x[11:]) for x in p])
        comparisons = ["JS"]
        if arm == "full":
            scores["P"] = list(map(Fraction, record["reference"]))
            scores["R"] = [d+x[12] for d, x in zip(scores["P"], p)]
            comparisons += ["JR", "SR"]
        ranks = {k: ranking(v) for k, v in scores.items()}
        out[arm] = dict(
            cuts=path_diagnostics(p, record["reference"]),
            shared=len({r["shared"] for r in rows}), digit=len({r["digit"] for r in rows}),
            spread=float(max(c)-min(c)), C=list(map(float, c)),
            scores={k: list(map(float, v)) for k, v in scores.items()}, ranks=ranks,
            pairs={ab: compare(scores[ab[0]], scores[ab[1]], truth) for ab in comparisons})
    if "limited" in out:
        out["lf_change"] = max(abs(o["full"]["logp"][12]-o["limited"]["logp"][12]) for o in opts)
    return out


def summarize(rows, arm):
    data = [r[arm] for r in rows]
    result = dict(prompts=len(rows), codes=len({r["seed"] for r in rows}),
                  max_spread=max(d["spread"] for d in data),
                  varying_C=sum(d["spread"] > 0 for d in data),
                  varying_shared=sum(d["shared"] > 1 for d in data),
                  varying_digit=sum(d["digit"] > 1 for d in data),
                  scores={}, pairs={})
    paths = [d["cuts"] for d in data]
    result["exploratory"] = dict(
        any_change=sum(p["steps"] > 0 for p in paths),
        hidden_changes=sum(p["hidden"] for p in paths),
        max_steps=max(p["steps"] for p in paths),
        certified=sum(p["certified"] for p in paths),
        different_digit_scores=sum(p["digit_drift"] > 0 for p in paths),
        max_digit_drift=max(p["digit_drift"] for p in paths))
    if arm == "limited":
        result["exploratory"]["newline_changed"] = sum(r["lf_change"] > 0 for r in rows)
    for k in data[0]["ranks"]:
        ranks = [d["ranks"][k] for d in data]
        gold = [v[r["truth"]] for v, r in zip(ranks, rows)]
        result["scores"][k] = dict(
            wins=sum(g == 1 and v.count(1) == 1 for g, v in zip(gold, ranks)),
            top_ties=sum(v.count(1) > 1 for v in ranks),
            gold_histogram=[gold.count(i) for i in range(1, 11)])
    for k in data[0]["pairs"]:
        pairs = [d["pairs"][k] for d in data]
        result["pairs"][k] = dict(
            prompts=sum(bool(p["swaps"]) for p in pairs),
            codes=len({r["seed"] for r, p in zip(rows, pairs) if p["swaps"]}),
            swaps=sum(len(p["swaps"]) for p in pairs),
            robust=sum(p["robust"] for p in pairs),
            robust_prompts=sum(p["robust"] > 0 for p in pairs),
            ties=[sum(p["ties"][i] for p in pairs) for i in range(2)],
            gold_rank_changed=sum(d["ranks"][k[0]][r["truth"]] !=
                                  d["ranks"][k[1]][r["truth"]] for d, r in zip(data, rows)),
            **{key: sum(p[key] for p in pairs) for key in ("changed", "gained", "lost")})
    return result


def report(records):
    rows = [analyse(r) for r in records]
    hashes = "".join(r["options"][str(i)]["full"]["all"] for r in records for i in range(10))
    shams = [r for r in rows if "sham_mismatch" in r]
    summary = dict(ordered_full_sha256=sha256(hashes.encode("ascii")).hexdigest(),
                   sham_passes=10*len(shams), sham_mismatches=sum(len(r["sham_mismatch"]) for r in shams))
    for arm in ("full", "limited"):
        if arm in rows[0]:
            summary[arm] = {"all": summarize(rows, arm)}
            for pos in (0, 50):
                subset = [r for r in rows if r["position"] == pos]
                if subset:
                    summary[arm][str(pos)] = summarize(subset, arm)
    return summary, rows


def build(source=None, root=ROOT):
    inputs = load_inputs()
    outputs, summaries, table = {}, {}, {}
    for m in MODELS:
        path = root / (m + ".jsonl")
        expected = indices(m)
        if source:
            lines = [(source / m / f"{i:02d}.json").read_bytes() for i in expected]
        else:
            lines = path.read_bytes().splitlines()
        check(len(lines) == len(expected), "row count")
        records = [json.loads(line, object_pairs_hook=unique) for line in lines]
        for i, record in zip(expected, records):
            validate(record, m, i, inputs[i-1])
        outputs[path] = "".join(dump(r)+"\n" for r in records)
        summaries[m], table[m] = report(records)
        summaries[m]["jsonl_sha256"] = sha256(outputs[path].encode()).hexdigest()
    outputs[root/"summary.json"] = json.dumps(summaries, sort_keys=True, indent=2)+"\n"
    outputs[root/"data.js"] = "const trials = "+dump(table)+";\n"
    for path, content in outputs.items():
        if source:
            root.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content.encode())
        else:
            check(path.read_text(encoding="utf8") == content, f"stale {path.name}")
    return summaries


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", type=Path, help="package complete local run directories")
    for model, item in build(parser.parse_args().collect).items():
        print(model, item["full"]["all"]["pairs"]["JS"])
