"""Generate a compact data file for offline inspection of the two matched cohorts."""
import json

from .budget import check, read
from .family_audit import BASE, OLD, verify


def compact(row):
    def arm(a):
        stop = "E" if a["eos"] else "N" if a["newline"] else "C"
        return [a["predicted"], int(a["exact"]), stop]
    return [row["step"], arm(row["full"]), arm(row["split"])]


def script():
    verify()
    rows = [[q["seed"], q["position"], q["width"], s["size"], s["target_width"], compact(q), compact(s)]
            for q, s in zip(read(OLD/"pairs.json"), read(BASE/"pairs.json"))]
    return "const pairs="+json.dumps(rows, separators=(",", ":"))+"\n"


def check_view():
    check((BASE/"pairs.js").read_text(encoding="utf8") == script(), "stale timeline data")


if __name__ == "__main__":
    (BASE/"pairs.js").write_bytes(script().encode("ascii"))
