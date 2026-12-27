"""Can a measured one-row winner be recovered by any complete fixed-row pairing?"""
import argparse
from fractions import Fraction
from hashlib import sha256
import json

from .calibration_audit import require
from .evaluation_stats import solo_leader
from .pair_audit import read
from .pairing import _vector
from .primary_replay import BASE, DIGESTS


def best_margin(reference, pairs, target):
    """Maximize the target's lead, breaking equal leads by the best rival's index.

    Each completion's strongest rival is a bottleneck over endpoint scores.
    Use an exact integer scale. Reuse the same subset table for all partners.
    The subset method takes O(k 2^k) comparisons and O(2^k) stored states.
    """
    require(isinstance(reference, (tuple, list)) and 2 <= len(reference) <= 16
            and len(reference) % 2 == 0, "expected 2 to 16 candidates, even")
    n = len(reference)
    require(type(target) is int and 0 <= target < n, "target index")
    require(isinstance(pairs, (tuple, list)) and len(pairs) == n * (n - 1) // 2,
            "incomplete edge table")
    base = _vector(reference, n)
    raw = {}
    unit = max(den for _, den in base)
    for row in pairs:
        require(isinstance(row, (tuple, list)) and len(row) == 4, "invalid edge")
        i, j, x, y = row
        require(type(i) is int and type(j) is int and 0 <= i < j < n and (i, j) not in raw,
                "expected each edge once with smaller index first")
        a, b = _vector((x, y), 2)
        raw[i, j] = a, b
        unit = max(unit, a[1], b[1])

    def scale(pair):
        return pair[0] * (unit // pair[1])

    scores, threat = {}, {}
    for (i, j), (a, b) in raw.items():
        scores[i, j] = scale(base[i]) + scale(a)
        scores[j, i] = scale(base[j]) + scale(b)
        threat[i, j] = max((scores[i, j], -i), (scores[j, i], -j))

    # Store only the best bottleneck and the mate of the least remaining bit.
    cache = {}

    def complete(mask):
        if mask not in cache:
            first = mask & -mask
            i = first.bit_length() - 1
            remaining = mask ^ first
            mates = remaining
            best = None
            while mates:
                bit = mates & -mates
                mates ^= bit
                j = bit.bit_length() - 1
                rest = remaining ^ bit
                value = threat[i, j]
                if rest:
                    value = max(value, complete(rest)[0])
                option = value, j
                if best is None or option < best:
                    best = option
            cache[mask] = best
        return cache[mask]

    others = ((1 << n) - 1) ^ (1 << target)
    optimum = None
    for mate in range(n):
        if mate == target:
            continue
        mask = others ^ (1 << mate)
        rival = scores[mate, target], -mate
        if mask:
            rival = max(rival, complete(mask)[0])
        candidate = scores[target, mate] - rival[0], -rival[1], -mate
        if optimum is None or candidate > optimum:
            optimum = candidate
    gap, rival, negative_mate = optimum
    mate = -negative_mate
    matching = [tuple(sorted((target, mate)))]
    mask = others ^ (1 << mate)
    while mask:
        i = (mask & -mask).bit_length() - 1
        j = cache[mask][1]
        matching.append((i, j))
        mask ^= (1 << i) | (1 << j)
    cache.clear()
    return dict(gap=Fraction(gap, unit), rival=rival,
                matching=tuple(sorted(matching)),
                reachable=gap > 0 or (gap == 0 and target < rival))


def check_item(row):
    from .solo_oracle import enumerate_target

    target, _ = solo_leader(row)
    ref = row["table"]["reference"]
    pairs = [edge[:4] for edge in row["table"]["pairs"]]
    solution = best_margin(ref, pairs, target)
    truth = enumerate_target(ref, pairs, target)
    matching = solution["matching"]
    require(len(matching) == 5 and sorted(v for pair in matching for v in pair) == list(range(10)),
            "invalid witness")
    scores = {v: Fraction(ref[v]) + Fraction(raw) for i, j, x, y in pairs if (i, j) in matching
              for v, raw in ((i, x), (j, y))}
    rivals = (v for v in range(10) if v != target)
    rival = max(rivals, key=lambda i: (scores[i], -i))
    require(truth["total"] == 945 and rival == truth["rival"] == solution["rival"]
            and scores[target] - scores[rival] == truth["gap"] == solution["gap"]
            and solution["reachable"] == (truth["wins"] > 0), "optimal witness mismatch")
    return target, solution, truth


def archive(model):
    raw = (BASE / f"primary-{model}.jsonl").read_bytes()
    require(sha256(raw).hexdigest() == DIGESTS[model], "primary score digest")
    header, *lines = raw.splitlines()
    require(len(lines) == 1000 and read(header)["run"] == "primary", "expected 1,000 primary items")
    return lines


def one(model, index):
    require(1 <= index <= 1000, "item index must be in [1,1000]")
    row = read(archive(model)[index-1])
    target, solution, truth = check_item(row)
    from .choice_coverage import winner_counts

    table = row["table"]
    by_choice = winner_counts(table["reference"], [e[:4] for e in table["pairs"]])
    require(by_choice[target] == truth["wins"], "solo win count mismatch")
    return dict(index=index, model=model, target=target, target_letter=chr(65+target),
                wins_by_letter=dict(zip("ABCDEFGHIJ", by_choice)), target_wins=truth["wins"],
                total=truth["total"], unanimous=truth["unanimous"], **solution)


def replay_model(model):
    counts = dict(always=0, sometimes=0, never=0, adjacent_disagrees=0,
                  adjacent_misses_reachable=0, wheel_misses_reachable=0, best_margin_ties=0)
    unanimous_disagreements = []
    never_ids = []
    trace = sha256()
    for i, line in enumerate(archive(model), 1):
        target, solution, truth = check_item(read(line))
        wins = truth["wins"]
        counts["always" if wins == 945 else "never" if wins == 0 else "sometimes"] += 1
        counts["adjacent_disagrees"] += not truth["adjacent"]
        counts["adjacent_misses_reachable"] += wins > 0 and not truth["adjacent"]
        counts["wheel_misses_reachable"] += wins > 0 and not truth["sampled"]
        counts["best_margin_ties"] += solution["gap"] == 0
        if wins == 0:
            never_ids.append(i)
            if truth["unanimous"]:
                unanimous_disagreements.append(i)
        entry = [i, target, wins, str(solution["gap"]), solution["rival"], solution["matching"]]
        trace.update((json.dumps(entry, separators=(",", ":")) + "\n").encode())
    require(counts["adjacent_disagrees"] ==
            counts["adjacent_misses_reachable"] + counts["never"], "inconsistent reachability")
    return dict(**counts, unanimous_disagreements=unanimous_disagreements, never_ids=never_ids,
                witness_sha256=trace.hexdigest())


def replay():
    return {model: replay_model(model) for model in ("qwen", "fp")}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--model", choices=("qwen", "fp"), default="qwen")
    cli.add_argument("--item", type=int, help="one-based index, otherwise report the whole export")
    args = cli.parse_args()
    out = replay_model(args.model) if args.item is None else one(args.model, args.item)
    print(json.dumps(out, indent=2, default=str))
