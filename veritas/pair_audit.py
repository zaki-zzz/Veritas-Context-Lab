"""Rebuild the public pairing experiment using only the Python standard library."""
import argparse
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path

from .budget import check
from .cancel_audit import digest, probabilities, unique
from .pair_control import INDEX, SCHEDULES
from .pairing import EDGES, analyze, parse_pairs, schedules
from .partner_guard import certify
from .words import NAMES, ROOT as OLD, dump, inputs, metadata
from .words_audit import scores, validate as validate_solo

ROOT = OLD.parent / "pairs"
METRICS = ("changed", "correct_changed", "reversal", "robust", "tie", "varying")


def read(raw):
    return json.loads(raw, object_pairs_hook=unique)


def validate(record, name, index, row, old):
    validate_solo(old, name, index, row)
    check(set(record) == {"meta", "prefix", "cache", "reference", "before", "after",
                          "pairs", "repeat"}, "paired fields")
    meta = dict(env=metadata(name), index=index, input=sha256(dump(row).encode()).hexdigest())
    check(dump(record["meta"]) == dump(meta), "paired inputs")
    for key in ("prefix", "cache", "reference"):
        check(record[key] == old[key], "prefix drift: " + key)
    return validate_pairs(record, index)


def validate_pairs(record, index):
    probabilities(record["reference"], 10)
    digest(record["before"])
    check(record["before"] == record["after"], "twin cache drift")
    edges = record["pairs"]
    check([tuple(e[:2]) for e in edges] == list(EDGES[::1 if index % 2 else -1]), "order")
    check(dump(edges[0]) == dump(record["repeat"]), "repeat drift")
    seen = {}
    for edge in edges:
        check(len(edge) == 6, "edge schema")
        probabilities(edge[2:4], 2)
        for key, value in zip(edge[4:], edge[2:4]):
            digest(key)
            check(seen.setdefault(key, value) == value, "same logits, different scores")
    return parse_pairs(edges)


def leaders(v):
    m = max(v)
    return tuple(i for i, s in enumerate(v) if s == m)


def check_control(probe, record, baseline):
    check(probe["index"] == INDEX and probe["env"] == metadata("qwen"), "Q5 metadata")
    for key in ("prefix", "cache", "reference", "before", "after"):
        check(record[key] == probe[key], "Q5 " + key)
    check(probe["cache_after"] == probe["cache"], "solo cache")
    check(probe["solo"] == baseline, "solo output")
    measured = {(p[0], p[1]): p for p in record["pairs"]}
    expected = [(k, reverse) for reverse in (False, True) for k in SCHEDULES]
    check([(v["schedule"], v["reversed"]) for v in probe["runs"]] == expected, "runs")
    result = []
    for run in probe["runs"]:
        pairs = run["pairs"]
        check(len(pairs) == 5, "run length")
        total = list(map(F, record["reference"]))
        for edge, observed in zip(schedules()[run["schedule"]], pairs):
            i, j, x, y, a, b = measured[edge]
            ref = [j, i, y, x, b, a] if run["reversed"] else measured[edge]
            check(dump(observed) == dump(ref), "replayed logits or score drift")
            total[i] += F(x)
            total[j] += F(y)
        result.append(leaders(total))
    check(result[:2] == result[2:], "witness changed")
    return result


def masks(items):
    return [sum(1 << i for i in top) for top in items]


def describe(analysis, solo):
    return {**{k: analysis[k] for k in METRICS},
            "different_from_solo": sum(n for w, n in analysis["counts"].items() if w != solo),
            "top_sets": [{"choices": k, "n": n} for k, n in analysis["counts"].items()]}


def audit_row(record, row, solo, pairs):
    ref, correct = record["reference"], row["correct"]
    main = analyze(ref, pairs, correct)
    any_slot = analyze(ref, pairs, correct, False)
    check(set(main["counts"]) <= set(any_slot["counts"]), "missing schedule")
    check(main["changed"] == (main["swaps"] > 0), "exchange graph")
    grid = [[i, j, *pairs[i, j]] for i, j in EDGES if i < 5 <= j]
    worst = certify(ref, grid)
    chosen = worst["candidate"]
    # Independently check the quadratic guard against all feasible permutations.
    gaps, table = [], {}
    for i, j, x, y in grid:
        table[i, j] = F(ref[i]) + F(x), F(ref[j]) + F(y)
    for k, order in enumerate(schedules()):
        total = [None] * 10
        for i, j in order:
            total[i], total[j] = table[i, j]
        check(leaders(total) == main["winners"][k], "winner arithmetic")
        gaps.append(total[chosen] - max(s for i, s in enumerate(total) if i != chosen))
    index = schedules().index(tuple(enumerate(worst["partners"])))
    check(min(gaps) == gaps[index] == worst["gap"], "bad certificate")
    check(worst["stable"] == (not main["changed"] and not main["tie"]), "stable")
    detail = dict(index=record["meta"]["index"], solo=solo, fixed=describe(main, solo),
                  expanded=describe(any_slot, solo), swaps=main["swaps"],
                  witness=main["witness"], worst=index, margin=str(worst["gap"]))
    view = dict(scores=[[float(x), float(y)] for x, y in table.values()],
                top=masks(main["winners"]), witness=main["witness"], swaps=main["swaps"],
                worst=index, solo=solo, gap=float(worst["gap"]),
                expanded=detail["expanded"]["top_sets"])
    return detail, view


def aggregate(rows, group):
    result = {k: sum(r[group][k] for r in rows) for k in METRICS}
    result["indices"] = [r["index"] for r in rows if r[group]["changed"]]
    result["some_differ_from_solo"] = sum(r[group]["different_from_solo"] > 0 for r in rows)
    result["all_differ_from_solo"] = sum(r[group]["different_from_solo"] == (120 if group == "fixed" else 945)
                                         for r in rows)
    result["registers"] = len({(i - 1) // 2 for i in result["indices"]})
    return result


def rebuild(name, questions, records, control):
    details, views = [], []
    old = [read(s) for s in (OLD / (name + ".jsonl")).read_bytes().splitlines()]
    check(len(old) == len(questions) == 80 and len(records) == 80, "coverage")
    report = {}
    for i, (row, record, solo) in enumerate(zip(questions, records, old), 1):
        pairs = validate(record, name, i, row, solo)
        detail, view = audit_row(record, row, leaders(scores(solo)["K"]), pairs)
        if name == "qwen" and i == INDEX:
            baseline = [[solo["options"][str(j)][k] for k in ("cached", "branch")]
                        for j in range(10)]
            report["rechecked"] = check_control(control, record, baseline)
            check(report["rechecked"] == [(1,), (2,)] * 2, "witness changed")
            check(detail["witness"] == SCHEDULES, "witness IDs")
        views.append(view)
        details.append(detail)
    report.update(fixed=aggregate(details, "fixed"), expanded=aggregate(details, "expanded"),
                  swaps=sum(r["swaps"] for r in details), questions=details, calls=80*47)
    return report, views



def file_bytes(name):
    return (ROOT / name).read_bytes().replace(b"\r\n", b"\n")


def check_smol(records, info):
    """Reconstruct the eight downloaded Ubuntu files, sharing exact matches."""
    indices = (1, 2, 21, 22, 41, 42, 61, 62)
    check(info["indices"] == list(indices) and info["schedules_per_leader"] == 120,
          "Ubuntu indices")
    check(info["varying"] == info["repeated"] == info["caches"] == len(indices),
          "Ubuntu controls")
    files, reversals = [], []
    archive = read(file_bytes("ubuntu-smol42.json"))
    for index, winner in zip(indices, info["leaders"]):
        current = records[index-1]
        record = archive if index == 42 else current
        files.append((dump(record) + "\n").encode())
        result = analyze(record["reference"], parse_pairs(record["pairs"]), 0)
        check(result["counts"] == {(winner,): 120} and result["varying"], "Ubuntu leader")
        if result["reversal"]:
            reversals.append(index)
    check(len(files) == 8 and [sha256(b).hexdigest() for b in files] == info["sha256_by_index"],
          "Ubuntu file digest")
    check(sha256(b"".join(files)).hexdigest() == info["sha256"], "Ubuntu complete digest")
    check(reversals == info["reversals"], "Ubuntu reversals")
    alternate = read(dump(records[41]))
    edge, = [e for e in alternate["pairs"] if e[:2] == [2, 9]]
    edge[2] += 2**-52
    check(dump(archive) == dump(alternate), "SmolLM2 last-bit contrast")


def extensions(local, control, question):
    """Q5 only. Keep different hosts and the experimental decoder off the primary grid."""
    from .row_run import GRAPH
    data, report = {}, {}
    info = read(file_bytes("ubuntu.json"))["qwen"]
    linux = read(file_bytes("ubuntu-q5.json"))
    probe = read(file_bytes("ubuntu-control.json"))
    edited = read(file_bytes("row-q5.json"))
    check(sha256(file_bytes("ubuntu-q5.json")).hexdigest() == info["record"], "Ubuntu Q5")
    check(sha256(file_bytes("ubuntu-control.json")).hexdigest() == info["control"], "Ubuntu control")
    check(linux["meta"] == local["meta"] and linux["prefix"] != local["prefix"]
          and linux["cache"] != local["cache"], "host inputs and prefixes")
    check(edited["meta"] == dict(local["meta"], decoder=GRAPH), "edited decoder")
    check(all(edited[k] == local[k] for k in ("reference", "prefix", "cache", "before")),
          "changed decoder input")
    for label, record, check_run in (("ubuntu", linux, probe), ("split", edited, control)):
        for key in ("cache", "prefix"):
            digest(record[key])
        pairs = validate_pairs(record, INDEX)
        solo = leaders([F(a) + F(b[0]) for a, b in zip(record["reference"], check_run["solo"])])
        detail, view = audit_row(record, question, solo, pairs)
        if label == "ubuntu":
            check(check_control(probe, linux, probe["solo"]) == [(9,)] * 4,
                  "Ubuntu rerun")
            check(solo == (info["leader"],) and view["top"] == [1 << info["leader"]] * 120 and
                  detail["swaps"] == info["swaps"], "Ubuntu witness")
        else:
            check(solo == (2,) and view["top"] == [4] * 120, "row-local winner")
            outputs = [set() for _ in range(10)]
            for e in record["pairs"]:
                for i, x, h in zip(e[:2], e[2:4], e[4:6]):
                    outputs[i].add((x, h))
            check(all(len(group) == 1 for group in outputs), "row-local output drift")
            delta = [abs(next(iter(group))[0] - control["solo"][i][0])
                     for i, group in enumerate(outputs)]
            check(min(delta) > 0, "solo differences")
            detail["max_solo_difference"] = max(delta)
        data[label] = view
        report[label] = detail
    return data, report


def contents(questions, measurements, control):
    summary = {}
    data = {"inputs": [{k: q[k] for k in ("choices", "prompt", "shared", "correct",
                                          "domain", "person")} for q in questions],
            "order": [[j for _, j in edges] for edges in schedules()], "models": {}}
    out = {}
    for name, records in measurements.items():
        report, views = rebuild(name, questions, records, control)
        raw = "".join(dump(r) + "\n" for r in records)
        report["sha256"] = sha256(raw.encode()).hexdigest()
        summary[name] = report
        data["models"][name] = views
        out[name + ".jsonl"] = raw
    example = measurements["qwen"][INDEX-1]
    row = questions[INDEX-1]
    data["cases"], summary["qwen"]["extensions"] = extensions(example, control, row)
    if "smol" in measurements:
        check_smol(measurements["smol"], read(file_bytes("ubuntu.json"))["smol"])
    sample = dict(correct=row["correct"], choices=row["choices"], reference=example["reference"],
                  pairs=sorted(p[:4] for p in example["pairs"]))
    out["ten.json"] = dump(sample) + "\n"
    sample["pairs"] = [p for p in sample["pairs"] if p[0] < 5 <= p[1]]
    out["grid.json"] = dump(sample) + "\n"
    out["summary.json"] = json.dumps(summary, sort_keys=True, indent=2) + "\n"
    out["data.js"] = "const pairingData=" + dump(data) + ";\n"
    return out, summary


def load(name, folder):
    if folder is None:
        return [read(line) for line in (ROOT / (name + ".jsonl")).read_bytes().splitlines()]
    return [read((folder / name / f"{i:02d}.json").read_bytes()) for i in range(1, 81)]


def build(folder=None):
    if folder is not None:
        for name in ("control.json", "row-q5.json"):
            if (folder / name).exists():
                check(read((folder / name).read_bytes()) == read(file_bytes(name)),
                      "fresh control differs, retain it separately: " + name)
    measurements = {name: load(name, folder) for name in NAMES}
    control = read((ROOT / "control.json").read_bytes())
    out, summary = contents(inputs(), measurements, control)
    for name, text in out.items():
        path = ROOT / name
        if folder is None:
            check(path.read_text(encoding="utf8") == text, "changed file: " + name)
        else:
            path.write_bytes(text.encode())
    return summary


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--collect", type=Path, help="replace results from three complete runs")
    for key, result in build(cli.parse_args().collect).items():
        print(key, result["sha256"], result["fixed"], result["expanded"], result["swaps"])
