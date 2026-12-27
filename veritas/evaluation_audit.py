"""Replay two complete evaluation archives offline. Answer-key join is optional."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median

from .calibration_audit import outcome, read, require
from .calibration_report import sensitivity
from .cohort import SOURCE
from .evaluation_stats import contrasts, policies, solo_leader
from .heldout import lock, validate, validate_plan, NAMES
from .study import sha


def answers(source):
    require(sha(source)==SOURCE,"source digest")
    import duckdb
    with duckdb.connect() as db:
        values = db.execute("SELECT question_id, answer_index FROM read_parquet(?)",
                            [str(source)]).fetchall()
    require(len(dict(values))==len(values), "duplicate source ID")
    return dict(values)


def summarize(items, labels=None):
    output = dict(items=len(items),calls=57*len(items),
                  strict_losses=sum(d["loss"] for d in items),
                  missed_by_wheel=sum(d["miss"] for d in items),
                  initial_ties=sum(d["initial_tie"] for d in items),
                  worst_ties=sum(d["worst_tie"] for d in items),
                  solo_ties=sum(d["solo_tie"] for d in items))
    output["policies"] = {}
    for name in items[0]["policies"]:
        entries = [i["policies"][name] for i in items]
        stats = {k:sum(r[k] for r in entries) for k in ("route","disagrees","released_loss")}
        if labels is not None:
            change = Counter()
            for row, decision in zip(items,entries):
                correct = labels[row["qid"]]
                require(type(correct) is int and 0<=correct<10, "invalid answer")
                before = row["policies"]["adjacent"]["choice"]==correct
                after = decision["choice"]==correct
                change[int(before),int(after)] += 1
            stats.update(correct=change[1,1]+change[0,1],gained=change[0,1],lost=change[1,0])
        output["policies"][name] = stats
    return output


def analyze(path, name, cutoff, labels):
    from proof_case import matchings, round_robin
    first,*raw = path.read_bytes().splitlines()
    plan = read(first)
    validate_plan(plan)
    require(plan["env"]["name"]==name and len(raw)==1000, "export or count")
    schedules = tuple(matchings(range(10)))
    wheel = round_robin(list(range(10)))
    items, tables = [],[]
    durations = {k:[] for k in ("prefill","paired","solo","total")}
    for stamp,line in zip(plan["tokens"],raw,strict=True):
        record = read(line)
        validate(record,stamp,plan["process"])
        for k,t in record["timing_ns"].items():
            durations[k].append(t)
        tab = record["table"]
        tables.append(tab)
        result = outcome(tab,schedules,wheel)
        solo,tie = solo_leader(record)
        items.append(dict(qid=stamp["qid"],loss=result["worst"]<0,miss=result["missed"],
                          initial_tie=result["initial"]==0,worst_tie=result["worst"]==0,
                          solo_tie=tie,policies=policies(result,solo,cutoff)))
    stats = sensitivity(tables,summarize(items,labels))
    stats["timing_ns"] = {k:dict(total=sum(v),median=median(v),p95=sorted(v)[949])
                          for k,v in durations.items()}
    stats["archive_sha256"] = sha(path)
    return plan,items,stats


def audit(qwen,fp,source=None):
    config = lock()
    labels = None if source is None else answers(source)
    plans,rows,report = {},{},{}
    for name,path in zip(NAMES,(qwen,fp)):
        cutoff = config["calibration"][name]["cutoff_exact"]
        plans[name],rows[name],report[name] = analyze(path,name,cutoff,labels)
    stage = plans["qwen"]["run"]
    require(stage==plans["fp"]["run"] and
            plans["qwen"]["process"]!=plans["fp"]["process"],"run mismatch")
    aligned = []
    for a,b in zip(rows["qwen"],rows["fp"],strict=True):
        require(a["qid"]==b["qid"], "item mismatch")
        aligned.append(dict(qwen=a,fp=b))
    report["run"] = stage
    if stage=="primary":
        report["tests"] = contrasts(aligned)
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("qwen",type=Path)
    parser.add_argument("fp",type=Path)
    parser.add_argument("--source",type=Path)
    print(json.dumps(audit(**vars(parser.parse_args())),sort_keys=True))
