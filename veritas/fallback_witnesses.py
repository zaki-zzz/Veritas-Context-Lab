"""Explain each difference in fallback decisions on the published INT8 archive.

Python 3.10+. Run with the path to evidence/primary-qwen.jsonl from Veritas.
No model or answer key is required. Option labels use zero-based indices.
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

DIGEST = "423a727dab6e2b319820bb608023804a81dae5a4e3528d5cfaf3e5a62a6e4841"
OPTIONS = tuple(range(10))


def matchings(left):
    if not left:
        yield ()
        return
    for j in range(1, len(left)):
        for tail in matchings(left[1:j]+left[j+1:]):
            yield ((left[0], left[j]),)+tail


def replay(path):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Expected the pinned INT8 primary archive")
    rows = raw.splitlines()[1:]
    if len(rows) != 1000:
        raise ValueError("Expected 1000 questions")
    groups, cases = Counter(), []
    schedules = list(matchings(OPTIONS))
    if len(set(schedules)) != 945:
        raise ValueError("Enumeration incomplete")
    for index, line in enumerate(rows, 1):
        row = json.loads(line)
        tab = row["table"]
        # Scale binary64 terms to the common exact denominator before summing.
        terms = list(tab["reference"]) + [r["logp"] for r in row["solo"]]
        terms += [x for pair in tab["pairs"] for x in pair[2:4]]
        ratios = [x.as_integer_ratio() for x in terms]
        scale = max(d for _, d in ratios)
        v = [n*(scale//d) for n, d in ratios]
        score = {}
        for i, (a, b, *_) in enumerate(tab["pairs"]):
            score[a,b] = v[a]+v[20+2*i]
            score[b,a] = v[b]+v[21+2*i]
        target = max(OPTIONS, key=lambda i: score[i, i^1])
        solo = max(OPTIONS, key=lambda i: v[i]+v[i+10])
        low = min((s,i,j) for (i,j),s in score.items() if i == target)
        high = max((s,i,j) for (i,j),s in score.items() if i != target)
        bound = low[0]-high[0]
        if bound > 0:
            groups["neither"] += 1
            continue
        # A nonpositive lower bound needs explicit schedule enumeration.
        def margin(schedule):
            scores = [0]*10
            for a,b in schedule:
                scores[a], scores[b] = score[a,b], score[b,a]
            return scores[target] - max(scores[:target]+scores[target+1:])
        worst, witness = min((margin(m),m) for m in schedules)
        if worst < bound:
            raise ValueError("Inconsistent lower bound")
        if worst <= 0:
            groups["both"] += 1
            continue
        groups["range_only"] += 1
        l, h = low[1:], high[1:]
        shared = set(l) & set(h)
        if len(shared) != 1 or target != solo or index != tab["meta"]["index"]:
            raise ValueError("Unexpected overlap or decision")
        shared_id, = shared
        if shared_id == target:
            why = "rival paired with leader"
        elif shared_id == high[1]:
            why = "leader paired with rival"
        else:
            why = "same third candidate"
        cases.append(dict(index=index, question_id=tab["meta"]["qid"], leader=target, solo=solo,
                          leader_min_edge=l, rival_max_edge=h, shared=shared_id, reason=why,
                          independent_margin=bound/scale, feasible_margin=worst/scale,
                          min_margin_matching=witness, enumerated=len(schedules),
                          denominator=str(scale),
                          scores=[[str(score[i,j]) if i!=j else None for j in OPTIONS] for i in OPTIONS],
                          solo_scores=[str(v[i]+v[10+i]) for i in OPTIONS]))
    if groups != Counter(both=503, neither=483, range_only=14):
        raise ValueError(groups)
    return dict(source_sha256=DIGEST, groups=groups, conflicts=Counter(c["reason"] for c in cases),
                guard_only=0, different_solo_on_saved=sum(c["solo"]!=c["leader"] for c in cases), cases=cases)


def check(page="fallback.html"):
    """Verify the exact projection in the offline replay page."""
    text = Path(page).read_text(encoding="utf8")
    marker = '<script type="application/json" id="data">'
    if text.count(marker) != 1:
        raise ValueError("Missing or duplicate score projection")
    raw = text.split(marker)[1].split("</script>")[0]
    report = replay(Path("evidence/primary-qwen.jsonl"))
    if raw != json.dumps(report, indent=2, sort_keys=True) + "\n":
        raise ValueError("Score projection differs from the source archive")
    both = report["groups"]["both"]
    return dict(range_routes=both+report["groups"]["range_only"], exact_routes=both,
                conflicts=report["conflicts"], different_solo_on_saved=report["different_solo_on_saved"],
                range_only_ids=[c["index"] for c in report["cases"]])


if __name__ == "__main__":
    print(json.dumps(replay(sys.argv[1]),indent=2,sort_keys=True))
