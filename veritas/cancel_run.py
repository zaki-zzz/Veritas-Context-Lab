"""Fresh, batch-one likelihood calls for results/replay/CANCEL-PLAN.md."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from .boundary_probe import ARTIFACTS
from .budget import check, sha
from .equal_run import encode_arm, prepare
from .family_window import PROBE
from .scale_graph import BOUND
from .scale_probe import PROBE_SHA


def digest(x):
    return sha256(x.tobytes(order="C")).hexdigest()


def logp(x, ids):
    import numpy as np
    a = x.astype(np.float64)
    a -= np.max(a)
    z = float(np.log(np.exp(a).sum()))
    return [float(a[i])-z for i in ids]


def open_model(path, name):
    import numpy as np
    import onnxruntime as ort
    options = ort.SessionOptions()
    options.intra_op_num_threads = 5
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])
    heads, layers, vocab = (5,32,49152) if name=="smol" else (2,24,151936)
    empty = {k.name:np.zeros((1,heads,0,64),np.float32)
             for k in session.get_inputs() if k.name.startswith("past_key_values.")}
    check(len(empty)==layers*2,"cache shape")

    def run(ids, count, bound=None):
        n = len(ids)
        feed = dict(empty,input_ids=np.array([ids],np.int64),
                    attention_mask=np.ones((1,n),np.int64),
                    position_ids=np.arange(n,dtype=np.int64)[None,:])
        if bound is not None:
            feed[BOUND] = np.array([bound],np.int64)
        output, = session.run(["logits"],feed)
        check(output.shape==(1,n,vocab) and output.dtype==np.float32,"output layout")
        x = output[0,-count:].copy()
        check(np.isfinite(x).all(),"nonfinite output")
        return x
    return run


def score(x, ids):
    check(len(x)==len(ids)==13,"target length")
    return dict(logp=[logp(v,[target])[0] for v,target in zip(x,ids)],
                shared=digest(x[:11]), digit=digest(x[11]), all=digest(x))


def collect(name, qwen, smol, output, extend_fp=False):
    import numpy as np
    import onnxruntime as ort
    import tokenizers
    check(not extend_fp or name=="fp", "extension requires --name fp")
    m = "qwen" if name=="fp" else name
    root = smol if m=="smol" else qwen
    toks, plan = prepare(qwen,smol,m)
    tok = toks[m]
    base = root/("model.onnx" if name=="fp" else "model_quantized.onnx")
    probe = root/("probe128.onnx" if m=="smol" else "scale_probe.onnx")
    original_sha = sha(base)
    if name=="fp":
        check(original_sha==ARTIFACTS["fp"][1],"wrong FP32 export")
    else:
        check(sha(probe)==(PROBE if m=="smol" else PROBE_SHA),"wrong graph edit")
    env = dict(name=name,model=original_sha,probe=None if name=="fp" else sha(probe),
               ort=ort.__version__,numpy=np.__version__,tokenizers=tokenizers.__version__,
               threads=5,provider="CPUExecutionProvider")
    folder = output/name
    folder.mkdir(parents=True,exist_ok=True)
    run = open_model(base,m)
    edit = None if name=="fp" else open_model(probe,m)
    for index,row in enumerate(plan,1):
        if (output/"STOP").exists():
            return
        special = index in (1,2,67,68)
        if name=="fp" and special == extend_fp:
            continue
        answers = [encode_arm(tok,row["expected"][:-1]+str(i),"L") for i in range(10)]
        common = row[m]["L"][:11]
        digits = [a[11] for a in answers]
        newline = row[m]["L"][-1]
        check(len(set(digits))==10 and all(a==common+[d,newline] for a,d in zip(answers,digits)),
              "choice alignment")
        prefix = row[m]["tokens"]+common
        meta = dict(index=index,env=env,seed=row["seed"],position=row["position"],
                    expected=row["expected"],prompt_sha=row[m]["sha"],n=len(prefix)+1,
                    common=common,digits=digits,newline=newline)
        file = folder/f"{index:02d}.json"
        if file.exists():
            check(json.loads(file.read_bytes())["meta"]==meta,"different configuration")
            continue
        ref = run(prefix,1)[0]
        result = dict(meta=meta,reference=logp(ref,digits),reference_sha=digest(ref),options={})
        for i in (range(10) if index%2 else reversed(range(10))):
            ids = prefix+[digits[i]]
            x = run(ids,13)
            case = {"full":score(x,answers[i])}
            del x
            if edit is not None:
                case["limited"] = score(edit(ids,13,len(ids)-1),answers[i])
                if special:
                    case["sham"] = digest(edit(ids,13,len(ids)))
            result["options"][str(i)] = case
        temp = file.with_suffix(".tmp")
        temp.write_bytes((json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode())
        temp.replace(file)
        print(name,index,flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("qwen","smol","output"):
        parser.add_argument("--"+key,type=Path,required=True)
    parser.add_argument("--name",choices=("qwen","smol","fp"),required=True)
    parser.add_argument("--extend-fp", action="store_true", help="FP32 follow-up only, prompts 3 through 66")
    collect(**vars(parser.parse_args()))
