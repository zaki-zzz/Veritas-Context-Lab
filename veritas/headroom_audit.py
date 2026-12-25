"""Check native logs locally, then release paired counts without text or token IDs."""
import argparse
from collections import Counter
from itertools import groupby
import json
from pathlib import Path
import re

from .headroom import GAPS, MODEL, ORDER, SLOTS, WEIGHTS, check, schedule, write_json
from .probes import code

BASE = Path(__file__).resolve().parents[1] / "results/headroom"
OBS = {"evaluated", "prompt_n", "cache_n", "predicted", "stop", "flag", "exact"}
PAIR = {"seed", "position", "gap", "length", "sha", "common_prefix", "small", "large"}


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def design_ok(spec):
    check(spec == dict(schema=1, model=MODEL, order=ORDER, weights=WEIGHTS[MODEL],
                       binary=spec["binary"], conditions=list(schedule()))
          and re.fullmatch("[0-9a-f]{64}", spec["binary"]), "protocol differs")


def audit(root):
    spec = read(root / "design.json")
    design_ok(spec)
    check(len(list(root.glob("case-*.json"))) == len(spec["conditions"]), "case count")
    pairs = {}
    for block, items in groupby(enumerate(spec["conditions"]), key=lambda v: v[1]["block"]):
        log = (root / f"block-{block}.log").read_text(encoding="utf8", errors="replace")
        caps = re.findall(r"n_ctx_slot = (\d+)", log)
        stops = re.findall(r"stop processing: n_tokens = (\d+), truncated = (\d+)", log)
        lengths = re.findall(r"prompt eval time = +[0-9.]+ ms / +(\d+) tokens", log)
        cases = list(items)
        check(len(stops) == len(lengths) == len(cases), "extra or missing server events")
        for (i, m), (size, flag), length in zip(cases, stops, lengths):
            check(caps and set(caps) == {str(m["capacity"])}, "wrong server slot")
            r = read(root / f"case-{i:03}.json")
            check(all(m[k] == r[k] for k in m), "condition mismatch")
            expected = code(m["seed"], 1, "answer")
            check(r["expected"] == expected and r["exact"] is (r["answer"].strip() == expected),
                  "raw score mismatch")
            native, timing, tokens = r["native"], r["timings"], r["token_ids"]
            n = native["tokens_predicted"]
            check(native["stop"] is True and native["truncated"] is bool(int(flag))
                  and int(size) == m["length"]+n-1 and int(length) == m["length"],
                  "log and final event disagree")
            check(n == len(tokens) == timing["predicted_n"] and
                  all(type(t) is int and t >= 0 for t in tokens), "stream differs")
            key = m["gap"], m["seed"], m["position"]
            public = dict(evaluated=native["tokens_evaluated"], predicted=n,
                          prompt_n=timing["prompt_n"], cache_n=timing["cache_n"],
                          stop=native["stop_type"], flag=native["truncated"], exact=r["exact"])
            pairs.setdefault(key, {})[m["capacity"]] = public, tokens, r["sha"]
    exported = []
    for (gap, seed, pos), pair in sorted(pairs.items()):
        small, a, digest = pair[SLOTS[0]]
        large, b, second = pair[SLOTS[1]]
        check(digest == second, "mismatched prompts")
        prefix = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        exported.append(dict(seed=seed, position=pos, gap=gap, length=SLOTS[0]-gap, sha=digest,
                             small=small, large=large, common_prefix=prefix))
    return spec, exported


def summarize(pairs):
    expected = {(m["seed"], m["position"], m["gap"]) for m in schedule()}
    by_gap = {str(g): Counter() for g in GAPS}
    digests = set()
    for p in pairs:
        check(set(p) == PAIR and all(type(p[k]) is int for k in
              ("seed", "position", "gap", "length", "common_prefix")), "pair fields")
        key = p["seed"], p["position"], p["gap"]
        check(key in expected and p["length"] == SLOTS[0]-p["gap"], "duplicate or off-grid")
        expected.remove(key)
        check(re.fullmatch("[0-9a-f]{64}", p["sha"]) and p["sha"] not in digests, "bad digest")
        digests.add(p["sha"])
        a, b = p["small"], p["large"]
        for obs, cap in zip([a, b], SLOTS):
            check(set(obs) == OBS and type(obs["exact"]) is type(obs["flag"]) is bool,
                  "observation fields")
            check(all(type(obs[k]) is int for k in ("predicted", "evaluated", "cache_n", "prompt_n"))
                  and obs["evaluated"] == obs["prompt_n"] == p["length"] and obs["cache_n"] == 0,
                  "input evidence")
            check(0 < obs["predicted"] <= min(32, cap-p["length"])
                  and obs["stop"] in ("limit", "word", "eos"), "invalid generation")
        shortest = min(a["predicted"], b["predicted"])
        check(0 <= p["common_prefix"] <= shortest, "invalid prefix count")
        counts = by_gap[str(p["gap"])]
        counts.update(pairs=1, small_exact=int(a["exact"]), large_exact=int(b["exact"]),
                      small_flag=int(a["flag"]), large_flag=int(b["flag"]),
                      flagged_exact=int(a["flag"] and a["exact"]),
                      large_flagged_exact=int(b["flag"] and b["exact"]),
                      shorter_prefix_equal=int(p["common_prefix"] == shortest),
                      both=int(a["exact"] and b["exact"]),
                      small_only=int(a["exact"] and not b["exact"]),
                      large_only=int(b["exact"] and not a["exact"]),
                      neither=int(not a["exact"] and not b["exact"]),
                      large_word=int(b["stop"] == "word"),
                      small_word=int(a["stop"] == "word"),
                      flag_iff_large_reaches_gap=int(a["flag"] == (b["predicted"] >= p["gap"])),
                      ties=int(b["predicted"] == p["gap"]),
                      boundary=int(a["predicted"] == p["gap"]),
                      limited=int(a["stop"] == "limit"),
                      triple_equal=int(a["flag"] == (a["predicted"] == p["gap"]) ==
                                       (a["stop"] == "limit")))
    check(not expected, "missing pairs")
    total = Counter()
    for item in by_gap.values():
        total.update(item)
    return dict(by_gap=by_gap, total=total)


def verify(root=BASE):
    spec = read(root / "protocol.json")
    design_ok(spec)
    result = summarize(read(root / "pairs.json"))
    check(result == read(root / "summary.json"), "counts disagree")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--raw", type=Path)
    cli.add_argument("--export", type=Path)
    args = cli.parse_args()
    if args.export and not args.raw:
        cli.error("export requires local raw data")
    if args.raw:
        spec, pairs = audit(args.raw)
        result = summarize(pairs)
        if args.export:
            args.export.mkdir(parents=True, exist_ok=False)
            for name, obj in (("protocol", spec), ("pairs", pairs), ("summary", result)):
                write_json(args.export / (name+".json"), obj)
            verify(args.export)
    else:
        result = verify()
    print(json.dumps(result["total"], indent=2))


if __name__ == "__main__":
    main()
