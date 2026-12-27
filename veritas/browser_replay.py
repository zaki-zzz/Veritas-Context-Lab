"""Build the offline projection and verify a downloaded selection with Python."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from .calibration_audit import load, require, validate_one, validate_plan
from .pairing import EDGES, _scores

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "stability" / "tables.js"
PREFIX = "globalThis.VeritasTables="


def compact(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def digest(path):
    return sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def project():
    folder = ROOT / "evidence"
    out = {"schema": "veritas-calibration/1", "archives": {}, "items": []}
    for name in ("int8", "fp32"):
        path = folder / f"calibration-{name}.jsonl"
        plan, rows = load(path)
        validate_plan(plan)
        require(len(rows) == len(plan["tokens"]) == 200, "expected 200 items")
        out["archives"][name] = digest(path)
        for i, (row, stamp) in enumerate(zip(rows, plan["tokens"])):
            validate_one(row, stamp, plan["process"])
            if name == "int8":
                out["items"].append({"qid": stamp["qid"]})
            item = out["items"][i]
            require(item["qid"] == stamp["qid"], "unpaired question")
            scores, denominator = _scores(row["reference"], {
                (a, b): (x, y) for a, b, x, y, *_ in row["pairs"]
            })
            item[name] = [str(denominator), *[str(v) for edge in EDGES for v in scores[edge]]]
    fixture = folder / "layer-inputs.json"
    out["archives"]["layers"] = digest(fixture)
    out["synthetic"] = json.loads(fixture.read_bytes())
    return out


def javascript(data):
    return PREFIX + compact(data) + ";\n"


def check():
    data = project()
    require(TARGET.read_text(encoding="utf8") == javascript(data), "stale browser projection")
    return dict(items=len(data["items"]), exports=2, scores_per_item=2*len(EDGES),
                sha256=digest(TARGET))


def index(value, limit):
    require(type(value) is int and 0 <= value < limit, "out of range")
    return value


def expected(data, p):
    from proof_case import matchings, rational_batch, round_robin
    name = p["source"]
    basics = {"schema": "veritas-selection/1", "source": name,
              "archive": data["archives"][name]}
    if name == "layers":
        net = data["synthetic"]
        ids = p["batch"]
        target = index(p["target"], len(net["rows"]))
        require(type(ids) is list and len(ids) in net["batches"] and target in ids,
                "invalid target or batch")
        for i in ids:
            index(i, len(net["rows"]))
        require(sorted(set(ids)) == ids, "invalid row order")
        peaks, scores = rational_batch(net["rows"], net["layers"], ids)
        return dict(basics, target=target, batch=ids, peaks=list(map(str, peaks)),
                    score=str(scores[target]), fixture=net)
    require(name in ("fp32", "int8"), "unknown export")
    item = data["items"][index(p["item"], len(data["items"]))]
    orders = list(matchings(range(10)))
    k = index(p["schedule"], len(orders))
    divisor, *nums = map(int, item[name])
    table = {e: (nums[2*i], nums[2*i+1]) for i, e in enumerate(EDGES)}

    def values(order):
        scores = [0]*10
        for a, b in order:
            scores[a], scores[b] = table[a, b]
        return scores

    first = values(orders[0])
    leader = first.index(max(first))
    gaps = []
    for order in orders:
        scores = values(order)
        own = scores.pop(leader)
        gaps.append(own - max(scores))
    wheel = set(round_robin(list(range(10))))
    return dict(basics, item=p["item"], qid=item["qid"], schedule=k,
                pairs=[list(e) for e in orders[k]], leader=leader,
                unit=str(divisor), totals=item[name][1:], gap=str(gaps[k]),
                minimum=str(min(gaps)), losses=sum(x < 0 for x in gaps),
                ties=gaps.count(0), wheel_losses=sum(g < 0 for g, o in zip(gaps, orders)
                                                     if o in wheel))


def verify(receipt):
    require(set(receipt) == {"payload", "sha256"}, "receipt fields")
    payload = receipt["payload"]
    require(sha256(compact(payload).encode()).hexdigest() == receipt["sha256"],
            "payload hash mismatch")
    require(compact(payload) == compact(expected(project(), payload)), "selection differs from source")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    actions = cli.add_mutually_exclusive_group()
    actions.add_argument("--build", action="store_true")
    actions.add_argument("--verify", type=Path)
    args = cli.parse_args()
    if args.build:
        TARGET.write_bytes(javascript(project()).encode())
    if args.verify:
        try:
            require(args.verify.stat().st_size < 65536, "receipt too large")
            verify(json.loads(args.verify.read_bytes()))
        except (ValueError, KeyError, IndexError, TypeError, OSError, RecursionError) as exc:
            cli.error(f"Invalid selection: {exc}")
        print("SELECTION MATCH")
    else:
        print(json.dumps(check()))
