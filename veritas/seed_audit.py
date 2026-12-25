"""Estimate an alert cutoff without using the held-out seed's outcomes."""
import json

from .boundary_audit import BASE, require


def folds(pairs, metadata):
    mapping = {r["sha"]: (r["seed"], r["width"], r["position"]) for r in metadata}
    expected = {(s, w, p) for s in range(1001, 1021) for w in (8, 10, 12) for p in (0, 50)}
    require(len(metadata) == len(mapping) == len(pairs) == len(expected)
            and set(mapping.values()) == expected and {r["sha"] for r in pairs} == set(mapping),
            "incomplete seed grid")
    rows = []
    for r in pairs:
        cap = r["common_prefix"]
        a, b = r["full"], r["split"]
        require(0 <= cap <= min(a["predicted"], b["predicted"]), "invalid prefix")
        step = 0 if a["predicted"] == b["predicted"] == cap else cap + 1
        flip = a["exact"] != b["exact"]
        require(step or not flip, "identical outputs with different scores")
        rows.append((*mapping[r["sha"]], step, flip))

    held = []
    for seed in sorted({row[0] for row in rows}):
        cutoff = max((n for s, _, _, n, flip in rows if s != seed and flip), default=0)
        held.extend((s, w, p, n, flip, cutoff) for s, w, p, n, flip in rows if s == seed)

    def tally(subset):
        alarms = [r for r in subset if 0 < r[3] <= r[5]]
        hits = sum(r[4] for r in alarms)
        return dict(pairs=len(subset), caught=hits, missed=sum(r[4] for r in subset)-hits,
                    other_alerts=len(alarms)-hits)

    return dict(total=tally(held),
                by_seed={str(s): dict(cutoff=c, **tally([r for r in held if r[0] == s]))
                         for s, c in sorted({(r[0], r[5]) for r in held})},
                by_cell={f"{w}/{p}": tally([r for r in held if r[1:3] == (w, p)])
                         for w, p in sorted({r[1:3] for r in held})},
                misses=[dict(seed=s, width=w, position=p, step=n, cutoff=c)
                        for s, w, p, n, flip, c in held if flip and n > c])


def compute(base=BASE):
    return folds(*(json.loads((base.parent/d/"pairs.json").read_bytes()) for d in ("prefill", "width")))


def verify(base=BASE):
    data = compute(base)
    require(json.loads((base/"folds.json").read_bytes()) == data, "seed results differ")
    return data


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
