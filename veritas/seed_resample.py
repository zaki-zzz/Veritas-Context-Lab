"""Descriptive sensitivity of net score changes to resampling whole seeds."""
from collections import Counter
from random import Random

from .budget import read, check
from .holdout_audit import BASE


def changes(rows, seeds):
    groups, affected, counts = Counter(), set(), Counter()
    for r in rows:
        seed = seeds[r["sha"]]
        counts[seed] += 1
        gain = int(r["split"]["exact"]) - int(r["full"]["exact"])
        groups[seed] += gain
        if gain:
            affected.add(seed)
    check(len(groups) == 20 and set(counts.values()) == {6}, "seed grouping")
    return [groups[k] for k in sorted(groups)], len(affected)


def compute():
    seed = {r["sha"]: r["seed"] for d in ("width","holdout")
            for r in read(BASE.parent/d/"pairs.json")}
    old, a = changes(read(BASE.parent/"prefill"/"pairs.json"), seed)
    new, b = changes(read(BASE/"pairs.json"), seed)
    rng = Random(36120)
    draws = []
    for _ in range(20000):
        first = sum(rng.choice(old) for _ in old)
        second = sum(rng.choice(new) for _ in new)
        draws.append(second-first)
    draws.sort()
    return dict(original=sum(old), fresh=sum(new), difference=sum(new)-sum(old),
                original_affected_seeds=a, fresh_affected_seeds=b,
                resampled_difference=[draws[499], draws[19499]])


if __name__ == "__main__":
    print(compute())
