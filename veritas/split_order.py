"""Same-runner split order controls. One fresh Python process per slot."""
import argparse
from collections import Counter
from fractions import Fraction
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from . import split_live as live
from .calibration_audit import require
from .cpu_repeat import FLAGS, cpu
from .words import dump


PLAN = {1: ("Linux", "ABBA"), 2: ("Linux", "BAAB"), 3: ("Windows", "ABBA")}
CONTRASTS = ((0, 1, "order"), (3, 2, "order"), (0, 3, "repeat"), (1, 2, "repeat"))


def host():
    if platform.system() != "Windows":
        return cpu()
    # Runner display name only. On restricted Windows installations use the
    # family/model string. Neither probe requests a processor or device ID.
    try:
        command = "Get-CimInstance Win32_Processor | Select-Object -First 1 -ExpandProperty Name"
        name = subprocess.check_output(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
            text=True, timeout=30, creationflags=subprocess.CREATE_NO_WINDOW).strip()
    except (OSError, subprocess.SubprocessError):
        name = ""
    if not name:
        name = os.environ.get("PROCESSOR_IDENTIFIER") or platform.machine()
    # Windows lacks /proc/cpuinfo. Report just supported process features.
    from ctypes import windll
    probe = windll.kernel32.IsProcessorFeaturePresent
    flags = [flag for code, flag in ((39, "avx"), (40, "avx2"), (41, "avx512f"))
             if probe(code)]
    return dict(model=name, flags=flags)


def check_cpu(info):
    require(set(info) == {"model", "flags"}, "CPU fields")
    name, flags = info["model"], info["flags"]
    require(type(name) is str and re.fullmatch(r"[A-Za-z0-9 _@()+.,:-]{1,160}", name)
            and name.strip(), "CPU name")
    require(type(flags) is list and flags == sorted(set(flags)) and set(flags) <= FLAGS,
            "CPU flags")


def envelope(job, info, receipts):
    data = dict(version=1, job=job, os=PLAN[job][0], cpu=info, receipts=receipts)
    return dict(data=data, sha256=live.h.digest(dump(data)))


def collect(job, model, source, path):
    family, sequence = PLAN[job]
    require(platform.system() == family, "wrong OS")
    require(not path.exists(), "new output path required")
    info = host()
    check_cpu(info)
    receipts = []
    with TemporaryDirectory() as temp:
        for slot, letter in enumerate(sequence):
            lane = 1 if letter == "A" else 2
            dest = Path(temp) / f"slot-{slot}.json"
            subprocess.run([sys.executable, "-B", "-m", "veritas.split_live", "collect",
                            str(lane), str(model), str(source), str(dest)], check=True)
            receipts.append(live.h.read(dest.read_bytes()))
    with path.open("xb") as out:
        out.write((dump(envelope(job, info, receipts)) + "\n").encode("ascii"))


def occurrences(frames):
    """Keep first and second occurrences distinct even across layout orders."""
    return {name: [f for f in frames if f["name"] == name] for name in live.LAYOUTS}


def classify(item):
    # A strict loss and a winner change differ on ties and on changed baselines.
    gaps = [Fraction(x) for x in item["table"]["leads"]]
    item["hidden"] = min(gaps[0], gaps[-1]) > 0 and min(gaps[1:-1]) < 0
    frames = occurrences(item["layouts"])
    item["m_loss"] = [Fraction(m["lead"]) < 0 for m in frames["M"]]
    item["pm_change"] = [p["winners"][0] != m["winners"][0]
                         for p, m in zip(frames["P"], frames["M"])]


def contrast(receipts, a, b, kind):
    # The slots have already passed complete coverage and order validation.
    first, second = ({x["live"]["table"]["meta"]["index"]: x
                      for x in receipts[k]["data"]["items"]} for k in (a, b))
    table = Counter()
    layouts = {name: [Counter(), Counter()] for name in live.LAYOUTS}
    for index in live.ITEMS:
        x, y = first[index], second[index]
        table.update(live.table_difference(x["live"], y["live"]))
        left, right = occurrences(x["layouts"]), occurrences(y["layouts"])
        for name, counts in layouts.items():
            for i in range(2):
                counts[i].update(live.compare(left[name][i], right[name][i]))
    return dict(a=a, b=b, kind=kind, table=table, layouts=layouts)


def verify(job, path):
    """Validate four pinned transcripts and compute all four within-job contrasts."""
    require(type(job) is int and job in PLAN, "job")
    family, sequence = PLAN[job]
    packet = live.h.read(Path(path).read_bytes())
    require(set(packet) == {"data", "sha256"}, "job envelope")
    data = packet["data"]
    require(set(data) == {"version", "job", "os", "cpu", "receipts"}
            and type(data["version"]) is int and data["version"] == 1
            and type(data["job"]) is int and data["job"] == job and data["os"] == family,
            "job plan")
    require(live.h.digest(dump(data)) == packet["sha256"], "job digest")
    check_cpu(data["cpu"])
    receipts = data["receipts"]
    require(type(receipts) is list and len(receipts) == 4, "four slots required")
    slots = []
    with TemporaryDirectory() as temp:
        for i, letter in enumerate(sequence):
            dest = Path(temp) / f"slot-{i}.json"
            dest.write_bytes(dump(receipts[i]).encode("ascii"))
            result = live.verify(1 if letter == "A" else 2, dest)
            for item in result["items"]:
                classify(item)
            slots.append(result)
    require(len({s["process"] for s in slots}) == 4, "repeated process")
    calls = sum(slot["calls"] for slot in slots)
    require(calls == 2520, "job call budget")
    return dict(job=job, os=family, cpu=data["cpu"], calls=calls, order=sequence, slots=slots,
                contrasts=[contrast(receipts, *spec) for spec in CONTRASTS], sha256=packet["sha256"])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="command", required=True)
    for mode in ("collect", "verify"):
        p = modes.add_parser(mode)
        p.add_argument("job", type=int, choices=tuple(PLAN))
        if mode == "collect":
            p.add_argument("model", type=Path)
            p.add_argument("source", type=Path)
        p.add_argument("path", type=Path)
    args = cli.parse_args()
    if args.command == "collect":
        collect(args.job, args.model, args.source, args.path)
    else:
        report = verify(args.job, args.path)
        # Emit short individual JSON lines instead of a single truncated CI line.
        for index, slot in enumerate(report.pop("slots")):
            print(dump(dict(slot=index, lane=slot["lane"], process=slot["process"],
                            hidden=[r["index"] for r in slot["items"] if r["hidden"]],
                            m_loss=[r["m_loss"] for r in slot["items"]],
                            pm_change=[r["pm_change"] for r in slot["items"]],
                            repeat=slot["repeat"], versus_table=slot["versus_table"])))
        print(dump(report))


if __name__ == "__main__":
    main()
