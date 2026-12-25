"""Replay the width study with independent output budgets in ONNX Runtime."""
import argparse
from pathlib import Path
import random
import socket
from hashlib import sha256

from .probes import digest
from .study import sha, write_json
from .width import SEEDS, check, prompts
from .width_audit import BASE, read, verify

SOURCE = 'onnx-community/Qwen2.5-0.5B-Instruct'
REVISION = '22942cb7d7ba4cc81bb4673549ca4d4614469b5e'
FILES = {
    'model_quantized.onnx': '41834041ab1b29eff9fc592f1a29a1844133aea35832ea9fa91682be13016100',
    'tokenizer.json': 'a8506e7111b80c6d8635951a02eab0f4e1a8e4e5772da83846579e97b16f61bf',
    'config.json': '777e01f0fbb3346eb229cb6fb278ed6533c1e4dcb9ebf4bed0f6e94ef17fa1b5',
}
ORDER = 265112
LIMITS = (10, 32)
ENDS = (151645, 151643)


def reference():
    verify()
    return {r['sha']:r for r in read(BASE/'pairs.json')}


def schedule():
    items = sorted(reference().values(), key=lambda r:(r['seed'],r['width'],r['position']))
    random.Random(ORDER).shuffle(items)
    for i,r in enumerate(items):
        for limit in (LIMITS if i % 2 == 0 else LIMITS[::-1]):
            yield dict(sha=r['sha'], limit=limit)


def rebuild(root):
    from tokenizers import Tokenizer
    path = root/'tokenizer.json'
    check(sha(path) == FILES[path.name], "unexpected tokenizer")
    tokenizer = Tokenizer.from_file(str(path)).compile()

    def tokens(text, special):
        return tokenizer.encode(text, add_special_tokens=special).ids

    rows = reference()
    rebuilt = {}
    for seed in SEEDS:
        for (pos, w), (index, probe, _) in prompts(tokens, seed):
            check(probe.digest in rows, f"prompt differs at seed {seed}, position {pos}, width {w}")
            r = rows[probe.digest]
            check((seed,pos,w,index,probe.offset) ==
                  (r['seed'],r['position'],r['width'],r['index'],r['offset']), "metadata changed")
            check(len(tokens(' '+probe.expected,False)) == r['spaced_width'], "spaced width")
            rebuilt[probe.digest] = probe
    check(len(rebuilt) == len(rows) == 120, "incomplete input reconstruction")
    return tokenizer, rebuilt


def initialize(root):
    import onnxruntime as ort
    for file in ('config.json','model_quantized.onnx'):
        check(sha(root/file) == FILES[file], f"wrong {file}")
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 5
    opts.inter_op_num_threads = 1
    session = ort.InferenceSession(str(root/'model_quantized.onnx'),opts,
                                   providers=['CPUExecutionProvider'])
    checks = read(root/'config.json')
    check(checks['num_hidden_layers']==24 and checks['num_key_value_heads']==2
          and checks['hidden_size']//checks['num_attention_heads']==64, 'unexpected architecture')
    check(session.get_providers()==['CPUExecutionProvider'], 'CPU required')
    return session


def outcome(tokenizer, ids, limit, expected):
    eos = ids[-1] in ENDS
    full = tokenizer.decode(ids[:-1] if eos else ids, skip_special_tokens=False)
    answer, lf, _ = full.partition('\n')
    return dict(predicted=len(ids), newline=bool(lf), eos=eos, budget=len(ids)==limit,
                exact=answer.strip()==expected, decoded=full)


def complete(session, tokenizer, probe, limit):
    import numpy as np
    past = [f'past_key_values.{i}.{kind}' for i in range(24) for kind in ('key','value')]
    outputs = [name.replace('past_key_values','present') for name in past]
    cache = {k:np.empty((1,2,0,64),dtype=np.float32) for k in past}
    ids = []
    start, current = 0, probe.tokens
    for _ in range(limit):
        end = start+len(current)
        feed = dict(input_ids=np.array([current], dtype=np.int64),
                    attention_mask=np.ones((1,end),dtype=np.int64),
                    position_ids=np.arange(start,end,dtype=np.int64)[None,:], **cache)
        logits, *kv = session.run(['logits',*outputs], feed)
        last = logits[0,-1]
        check(np.isfinite(last).all(), "nonfinite logits")
        tok = int(last.argmax())
        ids.append(tok)
        info = outcome(tokenizer,ids,limit,probe.expected)
        if info['newline'] or info['eos'] or info['budget']:
            return dict(token_ids=ids, **info)
        start,current,cache = end,[tok],dict(zip(past,kv))
        del logits,last,feed
    raise RuntimeError('missing stop')


def validate(row, meta, tokenizer, probe):
    check(all(row[k]==v for k,v in meta.items()) and digest(probe.tokens)==row['sha'],
          'checkpoint order')
    ids = row['token_ids']
    check(0 < len(ids) <= meta['limit'] and all(type(x) is int and 0 <= x < 151936 for x in ids),
          'bad output length or token')
    for n in range(1,len(ids)+1):
        info = outcome(tokenizer,ids[:n],meta['limit'],probe.expected)
        check((info['eos'] or info['newline'] or info['budget']) == (n==len(ids)),
              'incorrect stop point')
    check(row == dict(**meta,token_ids=ids,**info), 'output score or text changed')


def collect(model, root):
    import numpy, onnxruntime, tokenizers
    tokenizer, rebuilt = rebuild(model)
    print("Verified 120 token arrays",flush=True)
    spec = dict(schema=1, source=SOURCE, revision=REVISION, files=FILES, order=ORDER,
                cpu_threads=5, ort=onnxruntime.__version__, numpy=numpy.__version__,
                tokenizers=tokenizers.__version__, conditions=list(schedule()))
    design = root/'design.json'
    if design.exists():
        check(read(design)==spec, 'configuration differs')
    else:
        check(not any(root.iterdir()),'use an empty directory')
        write_json(design,spec)
    session = None
    for i,m in enumerate(spec['conditions']):
        if (root/'STOP').exists():
            return
        p = root/f"case-{i:03}.json"
        probe = rebuilt[m['sha']]
        if p.exists():
            validate(read(p),m,tokenizer,probe)
            continue
        if session is None:
            session = initialize(model)
        row = dict(**m,**complete(session,tokenizer,probe,m['limit']))
        validate(row,m,tokenizer,probe)
        write_json(p,row)
        if i%20 == 19 or not i:
            print(f"Verified {i+1} / 240",flush=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--model',type=Path, required=True)
    cli.add_argument('--out',type=Path)
    args=cli.parse_args()
    if not args.out:
        _, data = rebuild(args.model)
        print("Verified inputs",len(data))
        return
    root = args.out.resolve()
    root.mkdir(exist_ok=True,parents=True)
    with socket.socket() as lock:
        key = sha256(str(root).encode()).hexdigest()[:4]
        lock.bind(('127.0.0.1',24000+int(key,16)%12000))
        lock.listen(1)
        collect(args.model,root)


if __name__ == '__main__':
    main()
