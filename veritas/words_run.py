"""Replay the frozen English word grid. See results/replay/WORDS-PLAN.md."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from .budget import check, sha
from .cancel_run import digest, logp, score
from .words import NAMES, dump, encode, inputs, metadata


def cache_digest(state):
    h=sha256()
    for key,value in sorted(state.items()):
        h.update(key.encode("ascii"))
        h.update(value.tobytes(order="C"))
    return h.hexdigest()


def layout(name):
    """KV heads, decoder layers, head width and logit vocabulary."""
    if name == "llama3b":
        return 8, 28, 128, 128256
    if name == "smol":
        return 5, 32, 64, 49152
    if name in ("fp", "qwen"):
        return 2, 24, 64, 151936
    raise ValueError("unknown decoder layout")


def runner(name, path, *, x64_precision=False):
    import numpy as np
    import onnxruntime as ort
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=5
    opts.inter_op_num_threads=1
    if x64_precision:
        check(name in ("llama3b", "qwen") and x64_precision is True, "precision study scope")
        opts.add_session_config_entry("session.x64quantprecision", "1")
    session=ort.InferenceSession(str(path), opts, providers=["CPUExecutionProvider"])
    check(session.get_providers()==["CPUExecutionProvider"], "provider")
    heads,layers,width,vocab=layout(name)
    keys=[i.name for i in session.get_inputs() if i.name.startswith("past_key_values.")]
    check(len(keys)==layers*2, "past state")
    presents=["present."+k.split(".",1)[1] for k in keys]
    empty={k:np.zeros((1,heads,0,width),np.float32) for k in keys}

    def run(tokens, past=None, save=False, *, batched=False):
        past=empty if past is None else past
        start=past[keys[0]].shape[2]
        ids=np.asarray(tokens if batched else [tokens],np.int64)
        batch,length=ids.shape
        check(past[keys[0]].shape[0]==batch,"cache batch")
        end=start+length
        positions=np.arange(start,end,dtype=np.int64)[None,:]
        feed=dict(past,input_ids=ids,attention_mask=np.ones((batch,end),np.int64),
                  position_ids=np.repeat(positions,batch,axis=0))
        x,*state=session.run(["logits"]+(presents if save else []),feed)
        check(x.shape==(batch,length,vocab) and x.dtype==np.float32,"logits")
        if save:
            check(len(state)==len(keys) and all(t.shape==(batch,heads,end,width) and
                  t.dtype==np.float32 and np.isfinite(t).all() for t in state),"cache layout")
        return (x if batched else x[0]),dict(zip(keys,state))
    return run


def collect(name,root,output):
    import numpy as np
    import onnxruntime as ort
    import tokenizers
    rows=inputs()
    env=metadata(name)
    m="qwen" if name=="fp" else name
    path=root/("model.onnx" if name=="fp" else "model_quantized.onnx")
    tokpath=root/"tokenizer.json"
    check(sha(path)==env["model"] and sha(tokpath)==env["tokenizer"],"export")
    check((np.__version__,ort.__version__,tokenizers.__version__)==
          (env["numpy"],env["ort"],env["tokenizers"]),"environment")
    tok=tokenizers.Tokenizer.from_file(str(tokpath)).compile()
    run=runner(m,path)
    folder=output/name
    folder.mkdir(exist_ok=True,parents=True)
    for index,row in enumerate(rows,1):
        if (output/"STOP").exists():
            return
        a=row[m]
        check(encode(tok,row)==a,"token drift")
        prefix=a["prompt"]+a["common"]
        meta=dict(env=env,index=index,input=sha256(dump(row).encode()).hexdigest(),
                  cached=len(prefix),ascending=bool(index%2))
        dest=folder/f"{index:02d}.json"
        if dest.exists():
            check(json.loads(dest.read_bytes())["meta"]==meta,"previous experiment")
            continue
        x,state=run(prefix,save=True)
        check(np.isfinite(x[-1]).all(),"prefix logits")
        record=dict(meta=meta,cache=cache_digest(state),reference=logp(x[-1],a["words"]),
                    prefix=digest(x[-1]),options={})
        del x
        for choice in (range(10) if index%2 else reversed(range(10))):
            word=a["words"][choice]
            x,_=run(prefix+[word])
            check(np.isfinite(x[-13:]).all(),"full logits")
            full=score(x[-13:],a["common"]+[word,a["newline"]])
            full["newline"]=digest(x[-1])
            del x
            y,_=run([word],past=state)
            check(np.isfinite(y).all(),"cached logits")
            record["options"][str(choice)]=dict(full=full,cached=logp(y[0],[a["newline"]])[0],
                                                 branch=digest(y[0]))
        record["after"]=cache_digest(state)
        check(record["cache"]==record["after"],"modified prefix cache")
        tmp=dest.with_suffix(".tmp")
        tmp.write_bytes((dump(record)+"\n").encode())
        tmp.replace(dest)
        print(name,index,flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--name",choices=NAMES,required=True)
    cli.add_argument("--root",type=Path,required=True)
    cli.add_argument("--output",type=Path,required=True)
    collect(**vars(cli.parse_args()))
