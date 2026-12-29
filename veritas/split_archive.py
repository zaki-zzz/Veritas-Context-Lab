"""Offline validation of the order-control runs and the two-job illustration."""
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
import json

from . import split_live as live, split_order as order
from .calibration_audit import require
from .primary_replay import BASE
from .split_replay import scores, evaluate
from .split_receipts import FILES
from .words import dump


def example(row, frames=None):
    target = live.leaders(live.scores(live.project(row, live.ADJACENT)))[0]
    by_shape = live.summary(row, target)
    gaps = list(map(Fraction, by_shape["leads"]))
    data = dict(t=chr(65+target), worst=float(gaps[-1]), inner=float(min(gaps[1:-1])),
                hidden=min(gaps[0], gaps[5]) > 0 > min(gaps))
    for name, blocks in live.LAYOUTS.items():
        frame = live.project(row, blocks)
        if frames is not None:
            direct = [x for x in frames if x["name"] == name]
            require(len(direct) == 2 and all(not any(live.compare(x, frame).values()) for x in direct),
                    "page requires both executions to agree with the table")
            frame = direct[0]
        values = live.scores(frame)
        rival = max((v for v in live.LABELS if v != target), key=values.__getitem__)
        best, = live.leaders(values)
        data[name.lower()] = [chr(65+best), float(values[target]-values[rival]),
                              chr(65+rival), list(map(float, values))]
    return data


def check_example():
    _, old = live.historical()
    expected = {str(i): [example(row)] for i, row in old.items()}
    for lane, required in FILES.items():
        raw = (BASE / f"mixed-{lane}.json").read_bytes()
        require(sha256(raw).hexdigest() == required, "example receipt")
        for item in json.loads(raw)["data"]["items"]:
            row = item["live"]
            expected[str(row["table"]["meta"]["index"])].append(example(row, item["layouts"]))
    page = (BASE.parent/"split.html").read_text(encoding="utf8")
    line, = [s for s in page.splitlines() if s.startswith("const data=")]
    require(dump(json.loads(line[len("const data="):-1])) == dump(expected), "display data")
    return sha256(dump(expected).encode()).hexdigest()


def within(envelope, job):
    output = []
    for slot, packet in zip(job["slots"], envelope["data"]["receipts"], strict=True):
        check = []
        for row, item in zip(packet["data"]["items"], slot["items"], strict=True):
            truth = evaluate(*scores(row["live"]))
            require([r["lead"] for r in truth] == item["table"]["leads"], "order extrema")
            check.append(dict(index=item["index"], target=item["target"], hidden=item["hidden"],
                              m_losses=sum(item["m_loss"]), switches=sum(item["pm_change"]),
                              tied_schedules=sum(r["ties"] for r in truth)))
        output.append(dict(lane=slot["lane"], rows=check, layout_drift=slot["versus_table"],
                           pair_changes=slot["table_repeat_changes"], repeat=slot["repeat"]))
    require(len(output) == 4, "order slots")
    return dict(order=job["order"], cpu=job["cpu"], os=job["os"], calls=job["calls"],
                slots=output, contrasts=job["contrasts"])


def replay():
    out = {}
    first = []
    ids = set()
    for i in order.PLAN:
        path = BASE / f"mixed-order-{i}.json"
        data = live.h.read(path.read_bytes())
        job = order.verify(i, path)
        ids.update(slot["process"] for slot in job["slots"])
        out[str(i)] = within(data, job)
        first.append(data["data"]["receipts"][job["order"].index("A")])
    require(len(ids) == 12, "order process identity")
    contrasts = [order.contrast(first, a, b, "first-A") for a, b in combinations(range(3), 2)]
    return dict(example=check_example(), jobs=out, first_A=contrasts)


def compact():
    full = replay()
    summary = {}
    for key, job in full["jobs"].items():
        summary[key] = dict(calls=job["calls"], order=job["order"],
                            hidden=[[r["index"] for r in slot["rows"] if r["hidden"]]
                                    for slot in job["slots"]],
                            changed=[c["table"]["winners"] for c in job["contrasts"]])
    return dict(summary=summary, display=full["example"],
                trace=sha256(dump(full).encode()).hexdigest())



if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
