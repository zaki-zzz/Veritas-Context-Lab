"""Collect or check the locked evaluation, one export and one process per directory."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter_ns as clock
from uuid import uuid4

from .calibration import MANIFEST_SHA, cohort, inputs
from .calibration_audit import validate_one, require, read, validate_digest
from .cancel_audit import probabilities
from .cancel_run import digest as tensor_digest, logp
from .cohort import SOURCE, ROOT, digest
from .pair_run import decode_pairs, setup
from .words import dump, metadata
from .words_run import cache_digest

EVAL_TOKENS = "b777ffaea1190704d9b14844269edb8357e0464e231809931f5b54de46340499"
LOCK = ROOT/"evidence"/"evaluation-v1.json"
RUNS = ("primary","restart-1","restart-2")
NAMES = ("qwen","fp")
CLOCKS = {"prefill","paired","solo","total"}


def normalized(path):
    return sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()


def lock():
    data = read(LOCK.read_bytes())
    require(set(data)=={"protocol","tokens","calibration","host","runs","script"}, "lock fields")
    require(data["tokens"]==EVAL_TOKENS and data["runs"]==list(RUNS), "study lock")
    require(data["protocol"]==normalized(ROOT/"EVALUATION.md"), "protocol digest")
    require(data["script"]==normalized(Path(__file__)), "collector digest")
    require(set(data["calibration"])==set(NAMES), "missing control")
    for name, filename in zip(NAMES, ("calibration-int8.jsonl","calibration-fp32.jsonl")):
        item = data["calibration"][name]
        require(item["env"]==metadata(name) and item["sha256"]==normalized(LOCK.parent/filename),
                "calibration identity")
    return data


def validate_plan(plan):
    require(set(plan)=={"env","process","manifest","source","tokens","split","run","lock"},
            "plan fields")
    name = plan["env"]["name"]
    require(name in NAMES and dump(plan["env"])==dump(metadata(name)), "export")
    require(plan["manifest"]==MANIFEST_SHA and plan["source"]==SOURCE and
            plan["split"]=="evaluation" and plan["run"] in RUNS, "evaluation identity")
    job = plan["process"]
    require(type(job) is str and len(job)==32 and all(c in "0123456789abcdef" for c in job),
            "process")
    require(plan["lock"]==normalized(LOCK), "different protocol")
    tokens = plan["tokens"]
    require(digest(dump(tokens))==EVAL_TOKENS, "token commitment")
    require([s["qid"] for s in tokens]==[qid for qid,_ in cohort("evaluation")], "order")


def validate(row, stamp, job):
    require(set(row)=={"table","solo","solo_first","solo_cache","timing_ns"}, "record fields")
    tab = row["table"]
    validate_one(tab,stamp,job)
    require(row["solo_first"] is bool(stamp["index"]%2), "arm order")
    require(row["solo_cache"]==tab["cache"], "solo cache mutation")
    times = row["timing_ns"]
    require(set(times)==CLOCKS and all(type(t) is int and t>0 for t in times.values()), "timing")
    require(times["total"]>=sum(times[k] for k in CLOCKS-{"total"}) and
            tab["elapsed_ms"]==round((times["prefill"]+times["paired"])/1e6), "time accounting")
    solo = row["solo"]
    require(type(solo) is list and len(solo)==10, "ten solo calls")
    known = {k:s for _,_,x,y,a,b in tab["pairs"] for k,s in ((a,x),(b,y))}
    for i,branch in enumerate(solo):
        require(set(branch)=={"choice","logp","logits"} and type(branch["choice"]) is int and
                branch["choice"]==i, "solo order")
        probabilities([branch["logp"]],1)
        key = branch["logits"]
        validate_digest(key)
        require(known.setdefault(key,branch["logp"])==branch["logp"], "logit inconsistency")


def measure(run, tokens, stamp, job):
    import numpy as np
    meta = dict(**stamp,process=job)
    start = clock()
    x,state = run(tokens["prompt"]+tokens["common"],save=True)
    timing = {"prefill":clock()-start}
    # Release the long prompt matrix. decode_pairs uses only its final row.
    last = x[-1:].copy()
    del x
    original = cache_digest(state)
    solo_first = bool(stamp["index"]%2)
    solo = []
    for arm in (("solo","paired") if solo_first else ("paired","solo")):
        then = clock()
        if arm=="solo":
            for i, word in enumerate(tokens["words"]):
                values,_ = run([word],past=state)
                require(np.isfinite(values).all(),"nonfinite solo logits")
                score = logp(values[0],[tokens["newline"]])[0]
                solo.append(dict(choice=i,logp=score,logits=tensor_digest(values[0])))
        else:
            table = decode_pairs(run,tokens,meta,(last,state))
        timing[arm] = clock()-then
        require(cache_digest(state)==original, "prefix mutated")
    timing["total"] = clock()-start
    table["elapsed_ms"] = round((timing["prefill"]+timing["paired"])/1e6)
    record = dict(table=table,solo=solo,solo_first=solo_first,solo_cache=original,timing_ns=timing)
    return record


def save(path, data):
    tmp = path.with_suffix(".tmp")
    with tmp.open("xb") as stream:
        stream.write((dump(data)+"\n").encode())
    tmp.replace(path)


def collect(source,root,output,name,run):
    lock()
    require(not output.exists(), "use a new output directory")
    env,_,tok,engine = setup(name,root)
    rows = inputs(source,tok,"evaluation")
    job = uuid4().hex
    plan = dict(env=env,process=job,manifest=MANIFEST_SHA,source=SOURCE,split="evaluation",
                run=run,lock=normalized(LOCK),tokens=[s for s,_ in rows])
    validate_plan(plan)
    output.mkdir(parents=True)
    save(output/"plan.json",plan)
    for stamp,tokens in rows:
        if (output/"STOP").exists() or (output.parent/"STOP").exists():
            raise SystemExit("interrupted between items")
        i = stamp["index"]
        record = measure(engine,tokens,stamp,job)
        save(output/f"{i:04d}.json",record)
        validate(record,stamp,job)
        print(name,run,i,stamp["length"],record["timing_ns"]["total"]//1000000,flush=True)


def verify(path, export=None):
    lock()
    plan = read((path/"plan.json").read_bytes())
    validate_plan(plan)
    stamps = plan["tokens"]
    files = [path/f"{s['index']:04d}.json" for s in stamps]
    require(set(path.glob("*.json"))==set(files)|{path/"plan.json"} and
            not any(path.glob("*.tmp")), "incomplete process")
    lines = [dump(plan)]
    total = 0
    for file,stamp in zip(files,stamps):
        row = read(file.read_bytes())
        validate(row,stamp,plan["process"])
        total += row["timing_ns"]["total"]
        lines.append(dump(row))
    raw = ("\n".join(lines)+"\n").encode()
    if export is not None:
        with export.open("xb") as stream:
            stream.write(raw)
    return dict(sha256=sha256(raw).hexdigest(),items=len(stamps),calls=len(stamps)*57,
                total_ns=total,run=plan["run"],name=plan["env"]["name"])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode",required=True)
    c = modes.add_parser("collect")
    for flag in ("source","root","output"):
        c.add_argument("--"+flag,type=Path,required=True)
    c.add_argument("--name",choices=NAMES,required=True)
    c.add_argument("--run",choices=RUNS,required=True)
    v = modes.add_parser("verify")
    v.add_argument("path",type=Path)
    v.add_argument("--export",type=Path)
    args = vars(parser.parse_args())
    if args.pop("mode")=="verify":
        print(json.dumps(verify(**args),sort_keys=True))
    else:
        collect(**args)
