"""Recompute the word experiment with the standard library only."""
import argparse
from fractions import Fraction as F
from hashlib import sha256
import json
import math
from statistics import median
from pathlib import Path

from .budget import check
from .cancel_audit import EPS, compare, digest, dump, probabilities, unique
from .words import NAMES, PEOPLE, ROOT, TABLES, inputs, metadata

CONTRASTS = ("RK", "JS", "SR", "SK", "JK")
METHODS = "JSRKP"


def validate(record, model, index, row):
    key = "qwen" if model == "fp" else model
    meta = dict(env=metadata(model), index=index, ascending=bool(index % 2),
                input=sha256(dump(row).encode()).hexdigest(),
                cached=len(row[key]["prompt"])+len(row[key]["common"]))
    check(set(record) == {"meta","cache","after","reference","prefix","options"}
          and dump(record["meta"]) == dump(meta), "input or environment")
    for k in ("cache","prefix","after"):
        digest(record[k])
    check(record["cache"] == record["after"], "cache mutation")
    probabilities(record["reference"],10)
    check(math.fsum(map(math.exp,record["reference"])) <= 1+1e-12, "mass")
    check(set(record["options"]) == set("0123456789"), "choices")
    seen,lf = {},{}
    for opt in record["options"].values():
        check(set(opt)=={"full","branch","cached"}, "fields")
        full=opt["full"]
        check(set(full)=={"logp","all","shared","digit","newline"}, "full fields")
        probabilities(full["logp"],13)
        probabilities([opt["cached"]],1)
        for h in (full["all"],full["digit"],full["shared"],full["newline"],opt["branch"]):
            digest(h)
        terms=full["logp"][:11]
        check(seen.setdefault(full["shared"],terms)==terms, "shared log probabilities")
        for h,v in [(full["newline"],full["logp"][-1]),(opt["branch"],opt["cached"])]:
            check(lf.setdefault(h,v)==v, "same newline logits, different log probabilities")


def scores(record):
    opts=[record["options"][str(i)] for i in range(10)]
    full=[list(map(F,o["full"]["logp"])) for o in opts]
    p=list(map(F,record["reference"]))
    return dict(J=[sum(a) for a in full], S=[sum(a[-2:]) for a in full],
                R=[v+a[-1] for v,a in zip(p,full)],
                K=[v+F(o["cached"]) for v,o in zip(p,opts)], P=p)


def top(values):
    return [i for i,v in enumerate(values) if v==max(values)]


def gap(values):
    a,b=sorted(values,reverse=True)[:2]
    return a-b


def crossing(a, b):
    """First change to the maximizing set along the straight score segment."""
    leaders = top(a)
    i = leaders[0]
    if any(b[j] != b[i] for j in leaders):
        return dict(state="split", t=0.0, ratio="0+",
                    remaining=[j for j in leaders if b[j] == max(b[k] for k in leaders)])
    if len(leaders) == len(a):
        return {"state": "stable"}
    runner_score = max(v for j, v in enumerate(a) if j not in leaders)
    runners = [j for j, v in enumerate(a) if v == runner_score]
    # A challenger can reach i iff its final score is at least b[i].
    hits = {}
    for j, v in enumerate(b):
        if j not in leaders and v >= b[i]:
            margin = a[i] - a[j]
            hits[j] = F(margin) / (margin + (v - b[i]))
    if not hits:
        return {"state": "stable"}
    first = min(hits.values())
    challengers = [j for j, t in hits.items() if t == first]
    return dict(state="contact", t=float(first), ratio=str(first),
                challengers=challengers, runners=runners,
                missed=all(j not in hits for j in runners),
                later=all(j not in challengers for j in runners))


def assess(a,b,truth):
    result=compare(a,b,truth)
    delta=[v-u for u,v in zip(a,b)]
    span=max(delta)-min(delta)
    result["clear"]=result["changed"] and min(gap(a),gap(b))>EPS
    # A uniform additive shift cannot affect any comparison.
    result["safe"]=gap(a)>span
    check(not (result["changed"] and result["safe"]), "invalid bound")
    result["span"]=float(span)
    return result


def analyse(record,row):
    table=scores(record)
    opts=[record["options"][str(i)] for i in range(10)]
    contact=crossing(table["R"],table["K"])
    check((contact["state"]=="stable") == (top(table["R"])==top(table["K"])), "contact mismatch")
    return dict(contact=contact,
                index=record["meta"]["index"], domain=row["domain"], shift=row["shift"],
                position="first" if row["person"]==PEOPLE[0] else "last", truth=row["correct"],
                name=row["person"], choices=row["choices"], prompt=row["prompt"],
                answer=row["shared"], shared=len({o["full"]["shared"] for o in opts}),
                lf_changed=sum(o["full"]["newline"]!=o["branch"] for o in opts),
                lf_score_changed=sum(o["full"]["logp"][-1]!=o["cached"] for o in opts),
                full_lf=[o["full"]["logp"][-1] for o in opts], cache_lf=[o["cached"] for o in opts],
                tops={k:top(v) for k,v in table.items()},
                points={k:list(map(float,v)) for k,v in table.items()},
                pairs={k:assess(table[k[0]],table[k[1]],row["correct"]) for k in CONTRASTS})


def summarize(rows):
    pairs={}
    for key in CONTRASTS:
        results=[r["pairs"][key] for r in rows]
        changed=[r for r in rows if r["pairs"][key]["changed"]]
        groups={(r["domain"],r["shift"]) for r in changed}
        pairs[key]=dict(prompts=sum(bool(p["swaps"]) for p in results),
                        robust_prompts=sum(bool(p["robust"]) for p in results),
                        reversals=sum(len(p["swaps"]) for p in results),
                        robust_pairs=sum(p["robust"] for p in results),
                        tied_pairs=[sum(p["ties"][side] for p in results) for side in (0,1)],
                        registers=len(groups),both_positions=len(changed)-len(groups),
                        indices=[r["index"] for r in changed],
                        **{k:sum(p[k] for p in results) for k in ("changed","clear","gained","lost","safe")})
    drift=[abs(F(x)-F(y)) for r in rows for x,y in zip(r["full_lf"],r["cache_lf"])]
    hits = [r["contact"] for r in rows if r["contact"]["state"] == "contact"]
    contact = dict(n=len(hits), would_miss=sum(h["missed"] for h in hits),
                   first_outside=sum(h["later"] for h in hits),
                   median_t=median(h["t"] for h in hits) if hits else None)
    return dict(contact=contact,n=len(rows),pairs=pairs,median_drift=float(median(drift)),
                max_drift=float(max(drift)),shared_changed=sum(r["shared"]>1 for r in rows),
                newline_changed=sum(r["lf_changed"] for r in rows),
                newline_score_changed=sum(r["lf_score_changed"] for r in rows),
                tied={k:sum(len(r["tops"][k])>1 for r in rows) for k in METHODS},
                correct={k:sum(r["tops"][k]==[r["truth"]] for r in rows) for k in METHODS})


def fingerprint(records):
    h=sha256()
    for record in records:
        h.update((record["prefix"]+record["cache"]).encode("ascii"))
        for i in range(10):
            o=record["options"][str(i)]
            h.update((o["full"]["all"]+o["branch"]).encode("ascii"))
    return h.hexdigest()


def report(records,m):
    plan=inputs()
    check(len(records)==len(plan)==80,"incomplete collection")
    rows=[]
    for index,(record,row) in enumerate(zip(records,plan),1):
        validate(record,m,index,row)
        rows.append(analyse(record,row))
    groups={group:summarize([r for r in rows if group in (r["domain"],r["position"])])
            for group in (*TABLES,"first","last")}
    return dict(all=summarize(rows),groups=groups,sha256=fingerprint(records),calls=21*len(rows)),rows


def load(raw,m):
    if raw is None:
        lines=(ROOT/(m+".jsonl")).read_bytes().splitlines()
    else:
        files=sorted((raw/m).glob("*.json"))
        check([f.name for f in files]==[f"{i:02d}.json" for i in range(1,81)],"missing or extra rows")
        lines=[p.read_bytes() for p in files]
    return [json.loads(x,object_pairs_hook=unique) for x in lines]


def check_linux(smol):
    """Compare the Windows measurement with the separately reported Ubuntu aggregate."""
    u = json.loads((ROOT / "ubuntu.json").read_bytes(), object_pairs_hook=unique)
    check(u["model"] == "smol" and u["collector"] == "b1d6b281f25a7d7cee781b5d34e2d4fab72c81a4",
          "Ubuntu collector")
    a = smol["all"]
    for key in ("ort", "numpy", "tokenizers"):
        check(u[key] == metadata("smol")[key], "Ubuntu environment")
    check(u["calls"] == smol["calls"] and u["n"] == a["n"], "Ubuntu coverage")
    check(u["sha256"] == smol["sha256"], "Ubuntu digest")
    for key in ("indices", "changed", "reversals"):
        check(u[key] == a["pairs"]["RK"][key], "Ubuntu " + key)
    check(u["correct"] == {k: a["correct"][k] for k in "RK"}, "Ubuntu correct")


def build(raw=None):
    out,summary,data={},{},{}
    for m in NAMES:
        records=load(raw,m)
        summary[m],data[m]=report(records,m)
        path=ROOT/(m+".jsonl")
        out[path]="".join(dump(r)+"\n" for r in records)
        summary[m]["file_sha256"]=sha256(out[path].encode()).hexdigest()
    out[ROOT/"summary.json"]=json.dumps(summary,sort_keys=True,indent=2)+"\n"
    out[ROOT/"data.js"]="const observations="+dump(data)+";\n"
    for path,s in out.items():
        if raw is not None:
            path.write_bytes(s.encode())
        else:
            check(path.read_text("utf8")==s,"changed "+path.name)
    if raw is None:
        check_linux(summary["smol"])
    return summary


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--collect",type=Path,help="root of three complete measurement folders")
    for name,item in build(cli.parse_args().collect).items():
        print(name,item["sha256"],item["all"]["pairs"]["RK"])
