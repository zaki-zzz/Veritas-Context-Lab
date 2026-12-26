"""Replay the exported context-study denominators and pair counts using the standard library."""
import collections
import csv
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent / "results"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(folder):
    primary = folder.name == "primary"
    target = 360 if primary else 180
    rows = [json.loads(line) for line in (folder / "observations.jsonl").read_text().splitlines()]
    require(len(rows) == target, "unexpected number of requests")
    models = ["0.5B-Q4_K_M", "0.5B-Q8_0"] if primary else ["1.5B-Q4_K_M"]
    expected = {
        (m, c, seed, n, pos)
        for m in models
        for c in (4096, 8192)
        for n in (512, 2048, c - 64, c - 1, c, 2 * c)
        for seed in (43, 79, 137, 223, 307)
        for pos in (0, 50, 100)
    }
    prompts = {}
    outcomes = collections.Counter()
    refusals = collections.Counter()
    keyed = {}
    for r in rows:
        key = tuple(r[k] for k in ("model", "capacity", "seed", "length", "position"))
        require(key in expected, "duplicate or unexpected condition")
        expected.remove(key)
        require(not set(r).intersection({"expected", "answer", "error", "completed"}), "unfiltered fields")
        digest = r["prompt_sha256"]
        require(re.fullmatch("[a-f0-9]{64}", digest) is not None, "invalid prompt hash")
        require(prompts.setdefault(key[1:], digest) == digest, "prompt hashes disagree")
        label = r["classification"]
        if label in ("hit", "miss"):
            require(r["evaluated_tokens"] == key[3] and not r["truncated"], "ineligible answer")
            require(r["exact"] == (label == "hit"), "inconsistent answer flag")
        if label == "full_count_with_limit":
            require(r["truncated"] and r["output_limited"] and r["evaluated_tokens"] == key[3],
                    "inconsistent boundary evidence")
        if label == "http_400":
            refusals[key[3], key[1]] += 1
        keyed[r["model"], r["capacity"], r["case"]] = label
        outcomes[label] += 1
    require(not expected, "incomplete grid")
    messages = json.loads((folder / "diagnostics.json").read_text())["groups"]
    require({(x["input_tokens"], x["slot_tokens"]): x["observations"] for x in messages} == refusals,
            "refusal diagnostics disagree")
    for filename in ("by-length.csv", "by-position.csv"):
        groups = collections.defaultdict(collections.Counter)
        on = ["model", "capacity", "length"]
        if "position" in filename:
            on.append("position")
        for r in rows:
            groups[tuple(str(r[k]) for k in on)][r["classification"]] += 1
        with (folder / filename).open(newline="", encoding="utf8") as f:
            for entry in csv.DictReader(f):
                key = tuple(entry[k] for k in on)
                require(key in groups, "unexpected CSV row")
                g = groups.pop(key)
                require(sum(g.values()) == int(entry["n"]), "CSV request count")
                require(g["hit"] + g["miss"] == int(entry["eligible"]), "CSV denominator")
                for outcome in outcomes:
                    require(int(entry[outcome]) == g[outcome], "CSV class counts")
        require(not groups, "incomplete CSV")
    if primary:
        pairs = json.loads((folder / "pairs.json").read_text())
        require(len(pairs) == len({(x["case"], x["capacity"]) for x in pairs}) == 180,
                "unexpected pair count")
        for pair in pairs:
            values = [keyed[m, pair["capacity"], pair["case"]] for m in models]
            require(values == [pair["q4"], pair["q8"]], "pair classification")
            require(pair["both_scored"] == all(v in ("hit", "miss") for v in values), "pair denominator")
    print(folder.name, len(rows), dict(outcomes))


def main():
    files = json.loads((ROOT / "checksums.json").read_text())
    for path, expected in files.items():
        require(".." not in Path(path).parts and not Path(path).is_absolute(), "non-local path")
        data = (ROOT / path).read_bytes().replace(b"\r\n", b"\n")
        require(hashlib.sha256(data).hexdigest() == expected, "changed file " + path)
    verify(ROOT / "primary")
    if (ROOT / "larger").is_dir():
        verify(ROOT / "larger")
    from veritas.matched import design, summarize, WEIGHTS, MODEL, ORDER, LENGTH
    matched = ROOT / "matched"
    spec = json.loads((matched / "protocol.json").read_text())
    original = json.loads((ROOT / "primary/protocol.json").read_text())
    require(spec["weights"] == WEIGHTS[MODEL] and spec["model"] == MODEL
            and spec["binary"] == original["server_sha256"] and spec["length"] == LENGTH
            and spec["order_seed"] == ORDER and spec["cache_prompt"] is False
            and spec["matrix"] == json.loads(json.dumps(list(design()))), "matched design")
    rows = json.loads((matched / "observations.json").read_text())
    summary = summarize(rows)
    require(summary == json.loads((matched / "summary.json").read_text()), "matched count mismatch")
    print("matched", len(rows), summary)
    from veritas.headroom_audit import verify as check_headroom
    from veritas.headroom_audit import read
    headroom = ROOT / "headroom"
    require(read(headroom / "protocol.json")["binary"] == original["server_sha256"],
            "headroom server differs")
    data = read(headroom / "pairs.json")
    embedded = json.dumps(data, separators=(",", ":")).replace("<", r"\u003c")
    require("const data=" + embedded + ";" in (headroom / "index.html").read_text(encoding="utf8"),
            "interactive pairs differ")
    print("headroom", check_headroom()["total"])
    from veritas.width_audit import verify as check_width
    width = ROOT / "width"
    rows = read(width / "pairs.json")
    encoded = json.dumps(rows, separators=(",", ":")).replace("<", r"\u003c")
    require("const data=" + encoded + ";" in (width / "index.html").read_text(encoding="utf8"),
            "width page does not match data")
    print("width", check_width()["total"])
    from veritas.budget_audit import verify as check_budget
    print("budget", check_budget()["total"])
    from veritas.prefill_audit import verify as check_prefill
    print("prefill", check_prefill()["total"])
    from veritas.boundary_audit import verify as check_boundary
    print("boundary", check_boundary()["q-5"]["earlier_score"])
    from veritas.seed_audit import verify as check_seeds
    print("held-out seeds", check_seeds()["total"])
    from veritas.cancel_audit import build as cancellation
    print("Fixed-logit reversals", {m: d["full"]["all"]["pairs"]["JS"]["prompts"]
                                     for m, d in cancellation().items()})
    from veritas.pair_audit import build as check_assignments
    assignments = check_assignments()
    print("Fixed-slot leader changes", [item["fixed"]["changed"] for item in assignments.values()])
    from veritas.words_audit import build as check_words
    words = check_words()
    print('Newline winners changed', [words[m]['all']['pairs']['RK']['changed'] for m in ('qwen','smol','fp')])
    from veritas.cancel_extension import build as precision, check_ubuntu
    print("Matching candidate passes across hosts", check_ubuntu())
    print("Paired FP32 prompts", precision()["combined"]["full"]["all"]["prompts"])
    from veritas.equal_view import build as equal
    cube, grids = equal()
    print("Matched-length changes", [grids[m]['later']['changes'] for m in ('qwen','smol')],
          "exploratory cube disagreements", cube['disagree'])
    from veritas.scale_audit import verify as check_scale
    print("scale", check_scale()["pooled"]["shift"])
    from veritas.holdout_audit import verify as check_holdout
    print("fresh 14", check_holdout()["total"]["alerts"]["14"])
    from veritas.family_audit import verify as check_family
    from veritas.seed_resample import compute
    print("matched texts", check_family()["flips_by_text"])
    print("whole seeds", compute())
    from veritas.host_tokens import reference as control_ids
    print("SmolLM2 generated IDs", sum(map(len, control_ids().values())))
    from veritas.replay_view import check_view as check_replay
    check_replay()
    from veritas.space_case import verify as check_space
    print("Space example", check_space())
    from veritas.replay_horizon import verify as check_horizon
    print("Pairs continuing both ways", check_horizon())
    from veritas.format_view import check_view as check_format
    check_format()
    from veritas.format_host import verify as verify_format_host
    print("Matching SmolLM2 choices across hosts", verify_format_host()['choices'])
    print("Canonical spellings and character boundaries verified")
    from veritas.segment_view import build as check_segments
    print("Paired token sequences", list(check_segments(['development','fresh'])))
    from veritas.segment_host import verify as segment_repeat
    print("SmolLM2 choices in matching segmentation records", segment_repeat())
    from veritas.family_view import check_view
    check_view()
    from veritas.window_audit import verify as check_windows
    print("SmolLM2 prefix", check_windows()["prefix"])


if __name__ == "__main__":
    main()
