"""Compare a full or partial repeat against the original SmolLM2 measurements."""
import argparse
import json
from pathlib import Path

from .budget import check, read
from .family_audit import BASE, compare, flip, lengths, tally, validate_arm, verify

CONDITIONS = ("sha", "source", "text_sha", "size", "target_width")


def rates(rows):
    return dict(full_correct=sum(r["full"]["exact"] for r in rows),
                split_correct=sum(r["split"]["exact"] for r in rows),
                flips=sum(map(flip, rows)), window14=tally(rows)["alerts"]["14"],
                before_both=lengths(rows)["before_both"])


def compare_hosts(rows):
    """Align by input ID digest. A skipped input never counts as a match."""
    verify()
    frozen = read(BASE/"pairs.json")
    check(isinstance(rows, list) and 0 < len(rows) <= len(frozen), "empty or excessive repeat")
    lookup = {}
    for row in rows:
        check(isinstance(row, dict) and set(row) == set(frozen[0]), "unexpected fields")
        key = row["sha"]
        check(isinstance(key, str) and key not in lookup, "duplicate or invalid input")
        lookup[key] = row
    left = [row for row in frozen if row["sha"] in lookup]
    check(len(left) == len(rows), "unrecognized input")
    right = [lookup[row["sha"]] for row in left]
    for a, b in zip(left, right):
        check(all(type(b[k]) is type(a[k]) and b[k] == a[k] for k in CONDITIONS),
              "different prompt metadata")
        for arm in ("full", "split"):
            validate_arm(b[arm])
        common = b["common_prefix"]
        equal = compare(b["full"], b["split"], common)
        check(type(b["step"]) is int and b["step"] == (0 if equal else common+1),
              "inconsistent first divergence")

    def differences(key):
        return sum(key(a) != key(b) for a, b in zip(left, right))

    arms = {}
    for arm in ("full", "split"):
        arms[arm] = dict(score=differences(lambda r: r[arm]["exact"]),
                         length=differences(lambda r: r[arm]["predicted"]),
                         stop=differences(lambda r: tuple(r[arm][f] for f in ("eos", "newline", "budget"))))
    return dict(compared=len(left), missing=len(frozen)-len(left),
                reference=rates(left), repeat=rates(right),
                different_rows=differences(lambda r: r), arm_differences=arms,
                different_flip_status=differences(flip),
                different_step=differences(lambda r: r["step"]),
                common_flips=sum(flip(a) and flip(b) for a, b in zip(left, right)))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("pairs", type=Path)
    data = read(cli.parse_args().pairs)
    print(json.dumps(compare_hosts(data["pairs"] if isinstance(data, dict) else data), indent=2))
