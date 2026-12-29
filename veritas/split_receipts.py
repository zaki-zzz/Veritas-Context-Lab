"""Replay selected CPU jobs offline. Compare the fresh table to fresh executions."""
from fractions import Fraction
from hashlib import sha256
import json

from .calibration_audit import require
from .primary_replay import BASE
from .split_live import verify
from .split_replay import evaluate, scores

FILES = {
    1: "c56010e0185f3f01f9a702506d996779afdf082b71ab849cbf8346f7c38d7739",
    2: "1d4607eefa5b6b7439341a2bd6c38bf4b5d471b0094e32ff282d85d36200754d",
}


def observations(result, data):
    """Independently enumerate each table and preserve both layout repetitions."""
    rows = []
    for report, raw in zip(result["items"], data["items"], strict=True):
        grid, unit = scores(raw["live"])
        truth = evaluate(grid, unit)
        extrema = [r["lead"] for r in truth]
        require(extrema == report["table"]["leads"], "fresh table extrema")
        both = min(Fraction(extrema[0]), Fraction(extrema[5])) > 0
        hidden = both and min(map(Fraction, extrema)) < 0
        frames = report["layouts"]
        targets = [r for r in frames if r["name"] == "M"]
        rows.append(dict(item=report["index"], target=report["target"],
                         history_target=report["historical_target"],
                         winners=[r["winners"] for r in frames],
                         leads=[r["lead"] for r in frames], extrema=extrema,
                         tied_schedules=sum(r["ties"] for r in truth),
                         hidden=hidden, split_losses=[Fraction(r["lead"]) < 0 for r in targets]))
    return dict(rows=rows, calls=result["calls"], process=result["process"],
                repeat_pair_changes=result["table_repeat_changes"],
                repeat_layout_drift=result["repeat"], versus_table=result["versus_table"],
                versus_history=result["versus_history"], table_vs_history=result["table_vs_history"])


def replay():
    out = {}
    for lane, digest in FILES.items():
        path = BASE / f"mixed-{lane}.json"
        raw = path.read_bytes()
        require(sha256(raw).hexdigest() == digest, "mixed receipt identity")
        out[str(lane)] = observations(verify(lane, path), json.loads(raw)["data"])
    require(len({v["process"] for v in out.values()}) == 2, "distinct processes")
    return out


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
