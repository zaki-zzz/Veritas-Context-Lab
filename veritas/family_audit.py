"""Recompute matched-text results and the correct-completion length bound."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

from .budget import check, read
from .family import FILES, REVISION, SOURCE, inputs, validate
from .holdout_audit import BASE as OLD, tally, validate_arm
from .prefill_audit import prefix, project, compare

BASE = OLD.parent/"family"


def lengths(rows):
    """A different score requires different IDs no later than the correct stop."""
    hist = Counter()
    latest = 0
    leads = Counter()
    before_both = 0
    immediate = 0
    for row in rows:
        a, b = row["full"], row["split"]
        equal = compare(a, b, row["common_prefix"])
        step = 0 if equal else row["common_prefix"] + 1
        for arm in (a, b):
            if arm["exact"]:
                hist[arm["predicted"]] += 1
        if a["exact"] != b["exact"]:
            correct = a if a["exact"] else b
            check(0 < step <= correct["predicted"], "flip after correct stop")
            before_both += step < min(a["predicted"], b["predicted"])
            wrong = b if a["exact"] else a
            immediate += wrong["predicted"] == 1 and wrong["newline"]
            latest = max(latest, step)
            leads[correct["predicted"]-step] += 1
    return dict(correct_lengths={str(n): v for n, v in sorted(hist.items())},
                longest_correct=max(hist, default=None), last_flip=latest or None,
                before_both=before_both, wrong_first_id_newline=immediate,
                at_stop=leads[0], before_stop=sum(leads.values())-leads[0],
                lead_histogram={str(i): n for i, n in sorted(leads.items())})


def flip(row):
    return row["full"]["exact"] != row["split"]["exact"]


def summarize(rows):
    previous = read(OLD/"pairs.json")
    check(len(rows) == len(previous) == 120, "missing pairs")
    texts, ids, codes = set(), set(), {}
    for r, q in zip(rows, previous):
        check(set(r) == {"sha", "source", "text_sha", "size", "target_width", "full", "split",
                         "common_prefix", "step"} and r["source"] == q["sha"], "wrong pairing")
        for key, unique in (("sha", ids), ("text_sha", texts)):
            check(re.fullmatch("[0-9a-f]{64}", r[key]) and r[key] not in unique, "invalid digest")
            unique.add(r[key])
        check(type(r["size"]) is int and 258 <= r["size"] <= 264, "length")
        w = r["target_width"]
        check(type(w) is int and 8 <= w <= 12 and codes.setdefault((q["seed"],q["width"]), w) == w,
              "target width")
        for arm in ("full", "split"):
            validate_arm(r[arm])
        equal = compare(r["full"], r["split"], r["common_prefix"])
        check(type(r["step"]) is int and r["step"] == (0 if equal else r["common_prefix"]+1),
              "different step")
    overlap = Counter(("both" if flip(q) else "smol_only") if flip(r)
                      else ("qwen_only" if flip(q) else "neither") for r, q in zip(rows, previous))
    return dict(smol=tally(rows), qwen=tally(previous),
                flips_by_text={k: overlap[k] for k in ("both","smol_only","qwen_only","neither")},
                min_input=min(r["size"] for r in rows), max_input=max(r["size"] for r in rows),
                qwen_original_lengths=lengths(read(OLD.parent/"prefill"/"pairs.json")),
                qwen_fresh_lengths=lengths(previous), smol_lengths=lengths(rows))


def verify(folder=BASE):
    expected = dict(read(OLD/"setup.json"), source=SOURCE, revision=REVISION, files=FILES)
    check(read(folder/"setup.json") == expected, "configuration mismatch")
    results = summarize(read(folder/"pairs.json"))
    check(read(folder/"summary.json") == results, "summary mismatch")
    return results


def export(qwen, model, raw, out):
    tok, prompts, setup = inputs(qwen, model)
    check(read(raw/"protocol.json") == setup, "raw protocol")
    schedule = setup.pop("conditions")
    check(len(list(raw.glob("case-*.json"))) == len(schedule) == 240, "case count")
    rows = []
    for i in range(0, len(schedule), 2):
        arms = {}
        for j in (i, i+1):
            m = schedule[j]
            r = read(raw/f"case-{j:03}.json")
            validate(r, m, tok, prompts[m["sha"]])
            arms[m["size"]-m["first"]] = r
        a, b = arms[0], arms[1]
        check(a["sha"] == b["sha"], "input mismatch")
        cap = prefix(a["token_ids"], b["token_ids"])
        step = 0 if a["token_ids"] == b["token_ids"] else cap+1
        fields = {k: a[k] for k in ("sha", "source", "text_sha", "size", "target_width")}
        rows.append(dict(fields, full=project(a), split=project(b), common_prefix=cap, step=step))
    result = summarize(rows)
    out.mkdir()
    for key, value in (("setup",setup), ("pairs",rows), ("summary",result)):
        (out/(key+".json")).write_bytes((json.dumps(value, indent=2)+"\n").encode())
    return verify(out)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("qwen", "model", "raw", "out"):
        cli.add_argument("--"+name, type=Path)
    args = cli.parse_args()
    if any(vars(args).values()) and not all(vars(args).values()):
        cli.error("supply --qwen --model --raw --out together")
    result = export(**vars(args)) if args.raw else verify()
    print(json.dumps(result, indent=2))
