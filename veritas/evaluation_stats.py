"""Question-level matched comparisons with exact tests and declared families."""
from fractions import Fraction as F
from math import comb, sqrt

from .calibration_audit import require


def paired(a,b):
    """Binary event prevalence A minus B, conditional two-sided McNemar p."""
    require(len(a)==len(b)>0, "one matched pair per item")
    require(all(type(v) is bool for v in (*a,*b)), "expected binary outcomes")
    n = len(a)
    left = sum(x and not y for x,y in zip(a,b))
    right = sum(y and not x for x,y in zip(a,b))
    d = left+right
    tail = sum(comb(d,i) for i in range(min(left,right)+1))
    delta = left-right
    return dict(n=n,a_only=left,b_only=right,discordant=d,delta=str(F(delta,n)),
                null_se=sqrt(d)/n,
                paired_se=None if n==1 else sqrt((d-delta**2/n)/(n*(n-1))),
                exact_p=str(min(F(1),F(2*tail,2**d))))


def holm(pvalues):
    require(bool(pvalues), "empty family")
    queue = sorted((F(v),k) for k,v in pvalues.items())
    require(0 <= queue[0][0] <= queue[-1][0] <= 1, "p outside unit interval")
    previous = F(0)
    adjusted = {}
    for i,(p,key) in enumerate(queue):
        previous = min(F(1), max(previous,(len(queue)-i)*p))
        adjusted[key] = str(previous)
    return adjusted


def policies(outcome,solo,cutoff):
    """Separate exposure to a matching loss from a different batch-one decision."""
    require(type(solo) is int and 0<=solo<10, "solo decision")
    routes = {"adjacent":False,"full":True,"range":outcome["bound"]<=0,
              "guard":outcome["worst"]<=0}
    if cutoff is not None:
        require(F(cutoff)>=0, "negative cutoff")
        routes["margin"] = outcome["initial"] <= F(cutoff)
    return {k:dict(route=v,
                   released_loss=not v and outcome["worst"]<0,
                   disagrees=not v and outcome["target"]!=solo,
                   choice=solo if v else outcome["target"])
            for k,v in routes.items()}


def solo_leader(record):
    raw = record["table"]["reference"]
    scores = [F(ref)+F(cell["logp"]) for ref,cell in zip(raw,record["solo"],strict=True)]
    best = max(scores)
    return scores.index(best),scores.count(best)>1


def contrasts(items):
    """The planned tests require complete aligned arrays, with no adaptive subsets."""
    require(len(items)==1000, "require complete study")
    family = {}
    for key in ("loss","miss"):
        family["int8_vs_fp32_"+key] = paired(
            [r["qwen"][key] for r in items],[r["fp"][key] for r in items])
    for label,method in (("range_route","range"),("margin_route","margin"),
                         ("margin_disagrees","margin")):
        endpoint = label.split("_")[1]
        def arm(policy):
            return [r["qwen"]["policies"][policy][endpoint] for r in items]
        family[method+"_vs_guard_"+endpoint] = paired(arm(method),arm("guard"))
    adjusted = holm({k:r["exact_p"] for k,r in family.items()})
    return {k:dict(v,holm_p=adjusted[k]) for k,v in family.items()}
