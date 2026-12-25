"""Score margins and no-op controls on the two AA Qwen cases."""
import argparse
from hashlib import sha256
from pathlib import Path

from .budget import check, write_json
from .equal_patch import CELLS, mix, prefill_pair, same, step
from .equal_run import MODES, prepare, session_for


def top(scores):
    import numpy as np
    best = int(np.argmax(scores))
    other = scores.copy()
    other[best] = -np.inf
    second = int(np.argmax(other))
    return dict(ids=[best,second],logits=[float(scores[best]),float(scores[second])],
                six_minus_newline=float(scores[21])-float(scores[198]),
                digest=sha256(scores.tobytes()).hexdigest())


def collect_scores(session,layout,item):
    import numpy as np
    n,heads = len(item['tokens']),layout[1]
    states = {mode:prefill_pair(session,layout,item,mode)[0] for mode in MODES}
    result = []
    for j in range(1,10):
        token = item['L'][1+j]
        check(token==item['R'][1+j],'digit mismatch')
        entry = {}
        new = {mode:{} for mode in MODES}
        for cell in CELLS:
            raw = {}
            metrics = {}
            for mode,pair in states.items():
                vectors = []
                cache,_ = step(session,mix(pair,n,cell),[token],heads,vectors)
                if cell[0]==cell[1]:
                    natural = pair[cell[0]]
                    untouched,_ = step(session,natural,[token],heads,vectors)
                    check(same(vectors[0],vectors[1]) and
                          all(same(cache[k],untouched[k]) for k in cache), 'no-op drift')
                    new[mode][cell[0]] = untouched
                raw[mode] = vectors[0].astype('float64')
                metrics[mode] = top(vectors[0])
            diff = np.abs(raw['full']-raw['split'])
            metrics['max_abs'] = float(diff.max())
            metrics['argmax_abs'] = int(np.argmax(diff))
            entry[cell] = metrics
        states = new
        result.append(entry)
    return dict(sha=item['sha'],scores=result)


def collect(qwen,smol,out):
    toks,plan = prepare(qwen,smol,only='qwen')
    tok = toks['qwen']
    check(tok.decode([21])=='6' and tok.decode([198])=='\n','vocabulary')
    session,layout = session_for('qwen',qwen)
    out.mkdir(parents=True,exist_ok=True)
    for i in (0,1):
        write_json(out/f'{i}.json',collect_scores(session,layout,plan[i]['qwen']))
        print('verified score controls',i+1,flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('qwen','smol','out'):
        parser.add_argument('--'+key,type=Path,required=True)
    collect(**vars(parser.parse_args()))
