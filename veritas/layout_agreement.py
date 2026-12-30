"""Compare two top sets under the same partition. Pure Python, recorded scores."""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import combinations
import json

from . import split_live
from .calibration_audit import require
from .primary_replay import BASE
from .split_receipts import FILES
from .split_replay import LABELS, schedules, scores


def letters(indices):
    return "".join(chr(65 + i) for i in indices)


@lru_cache(maxsize=1)
def layouts():
    return tuple(s for group in schedules() for s in group)


def winners(row):
    """Preserve exact ties as a single category, e.g. AC for a top tie."""
    values, _ = scores(row)
    for plan in layouts():
        totals = [values[10 * i + j] for i, j in enumerate(plan)]
        best = max(totals)
        yield letters(i for i, x in enumerate(totals) if x == best)


def bound(changes, fields):
    """Minimum mismatches given the two histograms in each partner group.

    Rows already agreeing cancel before grouping. A positive residual for
    category X counts occurrences of X with no possible X on the other side.
    """
    residual = Counter()
    for layout, a, b in changes:
        key = tuple(layout[i] for i in fields)
        residual[key, a] += 1
        residual[key, b] -= 1
    return sum(x for x in residual.values() if x > 0)


def compare(plans, left, right):
    left, right = tuple(left), tuple(right)
    require(len(plans) > 0, "empty comparison")
    changes = [(s, a, b) for s, a, b in zip(plans, left, right, strict=True) if a != b]
    aligned = len(changes)
    baseline = bound(changes, ())
    for size in range(len(plans[0]) + 1):
        solutions = [fields for fields in combinations(range(len(plans[0])), size)
                     if bound(changes, fields) == aligned]
        if solutions:
            break
    else:
        raise ValueError("partitions do not uniquely identify observations")
    # Show one grouping in detail and retain every minimum key.
    key = solutions[0]
    groups = Counter((letters(s[i] for i in key), a, b) for s, a, b in changes)
    return dict(layouts=len(plans), left=dict(Counter(left)), right=dict(Counter(right)),
                marginal=baseline, aligned=aligned, hidden=aligned - baseline,
                minimum=[letters(fields) for fields in solutions],
                groups=[dict(partner=p, before=a, after=b, count=n)
                        for (p, a, b), n in sorted(groups.items())])


def replay():
    _, original = split_live.historical()
    before = {i: tuple(winners(row)) for i, row in original.items()}
    result = {}
    for lane, expected in FILES.items():
        path = BASE / f"mixed-{lane}.json"
        raw = path.read_bytes()
        require(sha256(raw).hexdigest() == expected, "mixed receipt digest")
        split_live.verify(lane, path)
        items = json.loads(raw)["data"]["items"]
        rows = {item["live"]["table"]["meta"]["index"]: item["live"] for item in items}
        require(rows.keys() == before.keys(), "unmatched indices")
        result[str(lane)] = {str(i): compare(layouts(), before[i], tuple(winners(rows[i])))
                             for i in sorted(rows)}
    return result


def compact():
    """Commit to every transition while keeping the review record short."""
    result = replay()
    raw = json.dumps(result, separators=(",", ":"), sort_keys=True).encode()
    rows = {lane: {i: f"{r['marginal']} / {r['aligned']} / {','.join(r['minimum']) or '-'}"
                   for i, r in cases.items()} for lane, cases in result.items()}
    return dict(sha256=sha256(raw).hexdigest(), unit="lower bound / aligned / minimum keys", lanes=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--zh", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--item", type=int, choices=split_live.ITEMS)
    args = parser.parse_args()
    data = replay()
    if args.item is not None:
        data = {lane: {str(args.item): rows[str(args.item)]} for lane, rows in data.items()}
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    print("每题 9,496 种布局。空集表示只看首选总数即可。"
          if args.zh else "9,496 layouts per item. A dash means the totals suffice.")
    print("Linux  题号  总数下界  实际不同  未显示  最小分组字母"
          if args.zh else "Linux  Item  Lower bound  Aligned   Gap  Smallest partner keys")
    for lane, rows in data.items():
        for i, r in rows.items():
            keys = ", ".join(r["minimum"]) or ("空集" if args.zh else "-")
            print(f"{lane:>5} {i:>5} {r['marginal']:>12} {r['aligned']:>8} {r['hidden']:>5}  {keys}")
            if args.item is not None:
                print("  原档 -> 复测" if args.zh else "  Original -> repeat")
                print(" ", r["left"], "->", r["right"])
                if r["minimum"][0]:
                    print("  按搭档分组，列出变化" if args.zh else "  Changes grouped by partner")
                for g in r["groups"]:
                    group = f"{r['minimum'][0]} / {g['partner']}   " if g["partner"] else ""
                    print(f"  {group}{g['before']} -> {g['after']}  {g['count']}")


if __name__ == "__main__":
    main()
