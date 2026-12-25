"""Balanced lookup prompts and shared metadata for the words experiment."""
from hashlib import sha256
import json
from pathlib import Path

from . import budget, family
from .budget import check
from .boundary_probe import ARTIFACTS
from .cancel_audit import ROOT as OLD, dump

ROOT = OLD.parent / "words"
NAMES = ("qwen", "smol", "fp")
PEOPLE = "Alice Ben Carol David Emma Frank Grace Henry Iris Jack".split()
TABLES = {
    "color": "red blue green white black yellow gold pink orange gray",
    "animal": "cat dog bird horse fish tiger lion bear mouse rabbit",
    "city": "Paris London Berlin Rome Tokyo Boston Madrid Miami Chicago Seattle",
    "symbol": "tree star fire water cloud moon stone sun mountain river",
}


def design():
    for key, values in TABLES.items():
        options = values.split()
        for shift in range(10):
            body = "\n".join(f"{name}: {options[(i+shift)%10]}" for i,name in enumerate(PEOPLE))
            for pos in (0,9):
                person = PEOPLE[pos]
                prompt = (f"Read this {key} register. Each person has one entry.\n{body}\n\n"
                          f"Question: Which {key} is listed for {person}?\nAnswer:")
                shared = f" According to the register, the {key} listed for {person} is"
                yield dict(domain=key, shift=shift, person=person, correct=(pos+shift)%10,
                           prompt=prompt, shared=shared, choices=options)


def encode(tok,row):
    def ids(s):
        seq=tok.encode(s,add_special_tokens=False).ids
        check(tok.decode(seq, skip_special_tokens=False)==s,"round trip")
        return seq
    p=ids(row["prompt"])
    common=ids(row["shared"])
    words=[ids(" "+word) for word in row["choices"]]
    lf=ids("\n")
    check(len(lf)==1 and len(set(map(tuple,words)))==10 and all(len(w)==1 for w in words),
          "single word IDs")
    for word,seq in zip(row["choices"],words):
        full=row["prompt"]+row["shared"]+" "+word+"\n"
        check(ids(full)==p+common+seq+lf,"natural tokenization changed")
    return dict(prompt=p,common=common,words=[w[0] for w in words],newline=lf[0])


def freeze(qwen,smol):
    from tokenizers import Tokenizer
    records=list(design())
    for name,folder,files in [("qwen",qwen,budget.FILES),("smol",smol,family.FILES)]:
        path=Path(folder)/"tokenizer.json"
        check(budget.sha(path)==files["tokenizer.json"],"tokenizer")
        tok=Tokenizer.from_file(str(path)).compile()
        for row in records:
            row[name]=encode(tok,row)
        print(name,sorted({(len(r[name]["prompt"]),len(r[name]["common"])) for r in records}))
    raw="".join(dump(r)+"\n" for r in records).encode()
    ROOT.mkdir(parents=True,exist_ok=True)
    (ROOT/"inputs.jsonl").write_bytes(raw)
    print("input digest",sha256(raw).hexdigest())


def metadata(name):
    base=family if name=="smol" else budget
    return dict(name=name,ort="1.32.0",numpy="2.5.5",tokenizers="1.0.1",threads=5,
                tokenizer=base.FILES["tokenizer.json"],provider="CPUExecutionProvider",
                model=ARTIFACTS["fp"][1] if name=="fp" else base.FILES["model_quantized.onnx"])


def inputs():
    raw=(ROOT/"inputs.jsonl").read_bytes().replace(b"\r\n",b"\n")
    check(sha256(raw).hexdigest()=="3ae3db7f34328585ebaafef22fff36144bf1713329fcc669d44d841c2cb3e38f","changed words input")
    rows=[json.loads(line) for line in raw.splitlines()]
    check([{k:v for k,v in r.items() if k not in ("qwen","smol")} for r in rows]==list(design()),
          "design mismatch")
    return rows


if __name__=="__main__":
    import sys
    freeze(*sys.argv[1:])
