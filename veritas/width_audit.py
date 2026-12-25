"""Compare fixed-length results to native server logs. Export counts only."""
import argparse
from collections import Counter
from itertools import groupby, product
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from .width import MODEL, WEIGHTS, prompts, server, sha

from .headroom_audit import OBS, read
from .width import (BINARY, LENGTH, LIMIT, POSITIONS, SEEDS, SLOTS, WIDTHS, check,
                    code, design, digest, schedule, write_json)

BASE = Path(__file__).resolve().parents[1]/"results/width"
FIELDS = {"seed", "width", "index", "offset", "position", "spaced_width", "small_lf", "large_lf", "sha", "small", "large", "common_prefix"}


def retokenize(root, binary, model):
    """Rebuild prompts. Decode every reported output sequence, including stops."""
    spec = read(root / "design.json")
    check(sha(binary) == spec["binary"] and sha(model) == WEIGHTS[MODEL], "binary/weights changed")
    cache, widths, endings = {}, {}, {}
    with TemporaryDirectory() as temp:
        with server(binary, model, SLOTS[1], Path(temp)/"tokens.log") as (client, _):
            for i,m in enumerate(schedule()):
                r = read(root/f"case-{i:03}.json")
                seed = m["seed"]
                if seed not in cache:
                    cache[seed] = dict(prompts(client.tokenize, seed))
                index, probe, ids = cache[seed][m["position"], m["width"]]
                check(r["index"] == index and probe.tokens == r["input_ids"]
                      and r["offset"] == probe.offset and r["target_ids"] == ids,
                      "cannot reconstruct input")
                out = client.post("/detokenize", {"tokens": r["token_ids"]})["content"]
                stop = r["native"]["stop_type"]
                suffix = out[len(r["answer"]):]
                endings[probe.digest, m["capacity"]] = len(suffix)
                check(stop in ("limit", "word") and out.startswith(" ")
                      and out.startswith(r["answer"]) and suffix in ("", "\n", "\n\n")
                      and (stop != "word" or suffix),
                      f"unexpected whitespace or stop in case {i}")
                spaced = client.tokenize(" "+probe.expected, False)
                widths[probe.digest] = len(spaced)
                if r["exact"]:
                    scored = r["token_ids"][:-1] if suffix else r["token_ids"]
                    check(scored == spaced, f"noncanonical exact answer {i}")
    return widths, endings


def extract(root, binary, model):
    spec = read(root/"design.json")
    check(spec == design(spec["binary"]), "changed schedule or weights")
    check(len(list(root.glob("case-*.json"))) == len(spec["conditions"]), "case count")
    widths, endings = retokenize(root, binary, model)
    paired = {}
    for block, rows in groupby(enumerate(schedule()), key=lambda p: p[1]["block"]):
        log = (root/f"block-{block}.log").read_text(encoding="utf8", errors="replace")
        slots = set(re.findall(r"n_ctx_slot = (\d+)", log))
        stops = re.findall(r"stop processing: n_tokens = (\d+), truncated = (\d+)", log)
        sizes = re.findall(r"prompt eval time = +[0-9.]+ ms / +(\d+) tokens", log)
        items = list(rows)
        check(len(items) == len(stops) == len(sizes), "unmatched log events")
        for (i, m), (size, flag), prompt in zip(items, stops, sizes):
            r = read(root/f"case-{i:03}.json")
            check(all(r[k] == v for k,v in m.items()), "wrong case")
            check(slots == {str(m["capacity"])} and int(prompt) == LENGTH, "wrong slot/input")
            inp, target, tokens = r["input_ids"], r["target_ids"], r["token_ids"]
            check(all(type(t) is int and t >= 0 for t in inp+target+tokens), "invalid ID")
            check(len(inp) == LENGTH and digest(inp) == r["sha"]
                  and len(target) == m["width"], "token sequence mismatch")
            expected = code(m["seed"], 1, "width", r["index"])
            check(r["expected"] == expected and r["exact"] is (r["answer"].strip() == expected),
                  "score mismatch")
            native, t = r["native"], r["timings"]
            n = native["tokens_predicted"]
            check(native["stop"] is True and native["truncated"] is bool(int(flag))
                  and int(size) == LENGTH+n-1 and len(tokens) == n == t["predicted_n"],
                  "log and stream disagree")
            public = dict(evaluated=native["tokens_evaluated"], predicted=n,
                          prompt_n=t["prompt_n"], cache_n=t["cache_n"],
                          stop=native["stop_type"], flag=native["truncated"], exact=r["exact"])
            key = m["seed"], m["width"], m["position"]
            paired.setdefault(key, {})[m["capacity"]] = public, r
    out = []
    for (seed, width, pos), pair in sorted(paired.items()):
        a, left = pair[SLOTS[0]]
        b, right = pair[SLOTS[1]]
        check(all(left[k] == right[k] for k in ("input_ids","target_ids","index","offset")),
              "different inputs")
        common = next((i for i,(x,y) in enumerate(zip(left["token_ids"],right["token_ids"]))
                       if x != y), min(a["predicted"], b["predicted"]))
        out.append(dict(seed=seed, width=width, position=pos, spaced_width=widths[left["sha"]], index=left["index"],
                        small_lf=endings[left["sha"], SLOTS[0]], large_lf=endings[left["sha"], SLOTS[1]],
                        offset=left["offset"], sha=left["sha"], small=a, large=b,
                        common_prefix=common))
    return spec, out


def summarize(rows):
    keys = set(product(SEEDS, WIDTHS, POSITIONS))
    by_width = {str(w): Counter() for w in WIDTHS}
    offsets, targets, hashes = {}, {}, set()
    gap = SLOTS[0]-LENGTH
    for r in rows:
        check(set(r) == FIELDS and all(type(r[k]) is int for k in FIELDS-{"sha","small","large"}),
              "bad row")
        s,w,p = r["seed"],r["width"],r["position"]
        check((s,w,p) in keys, "unknown or duplicate case")
        keys.remove((s,w,p))
        check(re.fullmatch("[0-9a-f]{64}", r["sha"]) and r["sha"] not in hashes, "bad digest")
        hashes.add(r["sha"])
        check(0 <= r["index"] < 2048 and 0 < r["spaced_width"] <= 13
              and targets.setdefault((s,w),(r["index"],r["spaced_width"])) ==
              (r["index"],r["spaced_width"]),
              "different target across positions")
        check(0 < r["offset"] < LENGTH and offsets.setdefault((s,p),r["offset"]) == r["offset"],
              "target moved across widths")
        a,b = r["small"],r["large"]
        for x,c,lf in zip((a,b),SLOTS,(r["small_lf"],r["large_lf"])):
            check(set(x) == OBS and type(x["flag"]) is type(x["exact"]) is bool
                  and all(type(x[k]) is int for k in ("evaluated","predicted","prompt_n","cache_n"))
                  and x["prompt_n"] == x["evaluated"] == LENGTH and x["cache_n"] == 0
                  and 0 < x["predicted"] <= min(LIMIT,c-LENGTH)
                  and x["stop"] in ("word","limit") and 0 <= lf <= 2 and (x["stop"] != "word" or lf), "invalid response")
            if x["exact"]:
                check(x["predicted"] == r["spaced_width"] + bool(lf),
                      "unexpected token count for correct response")
        shortest = min(a["predicted"], b["predicted"])
        check(0 <= r["common_prefix"] <= shortest,"bad prefix")
        by_width[str(w)].update(pairs=1, small_exact=a["exact"], large_exact=b["exact"],
            small_flag=a["flag"], large_flag=b["flag"], flagged_exact=a["flag"] and a["exact"],
            spaced_fits=r["spaced_width"]<=gap,
            fits_and_large_exact=b["exact"] and r["spaced_width"]<=gap,
            does_not_fit_and_large_exact=b["exact"] and r["spaced_width"]>gap,
            flag_with_newline=a["flag"] and bool(r["small_lf"]),
            flagged_exact_with_newline=a["flag"] and a["exact"] and bool(r["small_lf"]),
            flagged_exact_without_newline=a["flag"] and a["exact"] and not r["small_lf"],
            small_only=a["exact"] and not b["exact"], large_only=b["exact"] and not a["exact"],
            both=a["exact"] and b["exact"], neither=not a["exact"] and not b["exact"],
            prefix_match=r["common_prefix"]==shortest, tie=b["predicted"]==gap,
            matches_rule=a["flag"]==(b["predicted"]>=gap),
            matches_length=a["predicted"]==min(gap,b["predicted"]),
            small_limit=a["stop"]=="limit",large_limit=b["stop"]=="limit")
    check(not keys, "missing cases")
    check(len({code(s,1,"width",i) for (s,w),(i,_) in targets.items()}) == len(targets),
          "repeated target")
    check(all(offsets[s,0]<offsets[s,50] for s in SEEDS), "reversed positions")
    total = Counter()
    for row in by_width.values():
        total.update(row)
    return dict(by_width=by_width, total=total)


def verify(root=BASE):
    spec = read(root/"protocol.json")
    check(spec == design(BINARY if root == BASE else spec["binary"]), "protocol changed")
    result = summarize(read(root/"pairs.json"))
    check(read(root/"summary.json") == result,"summary differs")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw", type=Path)
    p.add_argument("--export", type=Path)
    p.add_argument("--server", type=Path)
    p.add_argument("--q4", type=Path)
    args = p.parse_args()
    if not args.raw:
        if args.export:
            p.error("export needs --raw")
        print(verify())
        return
    if not args.server or not args.q4:
        p.error("checking raw data also needs the original --server and --q4")
    spec, pairs = extract(args.raw, args.server.resolve(), args.q4.resolve())
    summary = summarize(pairs)
    print(summary)
    if args.export:
        args.export.mkdir(parents=True,exist_ok=False)
        for name, data in (("protocol",spec),("summary",summary),("pairs",pairs)):
            write_json(args.export/(name+".json"),data)
        verify(args.export)


if __name__ == "__main__":
    main()
