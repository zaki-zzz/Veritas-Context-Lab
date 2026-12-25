"""Greedy ONNX decoding with two ways to process the same prompt."""
import argparse
import random
import socket
from hashlib import sha256
from pathlib import Path

from .budget import (ENDS, FILES, REVISION, SOURCE, check, initialize, read, rebuild,
                     reference, validate, write_json)

ORDER = 262512
LIMIT = 32
FIRST = (246,245)


def schedule():
    labels = sorted(reference())
    random.Random(ORDER).shuffle(labels)
    for i, key in enumerate(labels):
        for size in (FIRST if i%2 == 0 else FIRST[::-1]):
            yield dict(sha=key,first=size,limit=LIMIT)


def plan():
    import tokenizers
    import numpy
    import onnxruntime
    return dict(schema=1, source=SOURCE, revision=REVISION, files=FILES, order=ORDER,
                cpu_threads=5, ort=onnxruntime.__version__, numpy=numpy.__version__,
                tokenizers=tokenizers.__version__, conditions=list(schedule()))


def decode(session, tok, prompt, first):
    """Bind caches by tensor name and verify the full prefix on each step."""
    check(len(prompt.tokens)==246 and first in FIRST, 'invalid prompt or split')
    return decode_cached(session, tok, prompt, first, 24, 2, ENDS)


def decode_cached(session, tok, prompt, first, layers, kv_heads, ends, *, forced_path=(), once=False):
    """Greedy decode for the two checked ONNX layouts with head size 64."""
    import numpy as np
    size = len(prompt.tokens)
    check(1 < size and first in (size, size-1), "invalid prefill schedule")
    cache_keys=[i.name for i in session.get_inputs() if i.name.startswith('past_key_values.')]
    names=[o.name for o in session.get_outputs()]
    check(len(cache_keys)==2*layers and len(names)==2*layers+1 and 'logits' in names,'wrong graph')
    feed={name:np.zeros((1,kv_heads,0,64),dtype='float32') for name in cache_keys}
    seen=0
    lengths=[]

    def step(chunk):
        nonlocal seen
        check(len(chunk)>0 and all(feed[k].shape==(1,kv_heads,seen,64) for k in cache_keys),
              'incomplete past cache')
        end=seen+len(chunk)
        feed['input_ids']=np.asarray(chunk,dtype='int64').reshape(1,-1)
        feed['attention_mask']=np.ones((1,end),dtype='int64')
        feed['position_ids']=np.arange(seen,end,dtype='int64').reshape(1,-1)
        result=dict(zip(names,session.run(None,feed)))
        for k in cache_keys:
            tensor=result['present.'+k.split('.',1)[1]]
            check(tensor.shape==(1,kv_heads,end,64),'wrong returned context')
            feed[k]=tensor
        lengths.append(end)
        seen=end
        final=result['logits'][0,-1].copy()
        check(np.isfinite(final).all(),'nonfinite logits')
        return int(np.argmax(final))

    token=step(prompt.tokens[:first])
    if first!=len(prompt.tokens):
        token=step(prompt.tokens[first:])
    check(seen==len(prompt.tokens),'incomplete prefill')
    ids=[]
    overrides=[]
    for n in range(1,LIMIT+1):
        if forced_path and not (once and overrides):
            check(n <= len(forced_path), 'reference exhausted without stopping')
            if token != forced_path[n-1]:
                overrides.append([n, token])
                token = forced_path[n-1]
        ids.append(token)
        eos=token in ends
        text=tok.decode(ids[:-1] if eos else ids, skip_special_tokens=False)
        answer=text.split('\n',1)[0]
        newline='\n' in text
        if eos or newline or n==LIMIT:
            return dict(token_ids=ids, decoded=text, predicted=n, newline=newline,
                        budget=n==LIMIT, eos=eos, exact=answer.strip()==prompt.expected,
                        cache_lengths=lengths,
                        **({"overrides": overrides} if forced_path else {}))
        token=step([token])
    raise AssertionError('unreachable')


def check_case(row,meta,tok,probe):
    restore=dict(row)
    seen=restore.pop('cache_lengths')
    expected=([245] if meta['first']==245 else [])+list(range(246,246+len(row['token_ids'])))
    check(seen==expected,'cache trace disagrees')
    validate(restore,meta,tok,probe)


def collect(root,model):
    tok,rebuilt=rebuild(model)
    design=plan()
    spec=root/'design.json'
    if spec.exists():
        check(read(spec)==design,'configuration changed')
    else:
        check(not any(root.iterdir()),'start with empty output')
        write_json(spec,design)
    session=None
    for i,m in enumerate(design['conditions']):
        if (root/'STOP').exists():
            return
        p=root/f'case-{i:03}.json'
        probe=rebuilt[m['sha']]
        if p.exists():
            check_case(read(p),m,tok,probe)
            continue
        if session is None:
            session=initialize(model)
        row=dict(**m,**decode(session,tok,probe,m['first']))
        check_case(row,m,tok,probe)
        write_json(p,row)
        if i in (0,1) or (i+1)%30==0:
            print(f'Checked {i+1}/240',flush=True)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--model',type=Path,required=True)
    cli.add_argument('--out',type=Path,required=True)
    args=cli.parse_args()
    root=args.out.resolve()
    root.mkdir(exist_ok=True,parents=True)
    with socket.socket() as guard:
        key=sha256(str(root).encode()).hexdigest()[:4]
        guard.bind(('127.0.0.1',24000+int(key,16)%12000))
        guard.listen(1)
        collect(root,args.model)


if __name__=='__main__':
    main()
