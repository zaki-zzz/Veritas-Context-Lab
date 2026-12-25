"""Exploratory single-step cache transplants. Never propagate a hybrid cache."""
import argparse
from pathlib import Path

from .budget import check, read, write_json
from .equal_run import ARMS, MODES, NAMES, prepare, session_for

SELECT = (0,1,66,67)
CELLS = ('LL','LR','RL','RR')


def step(session, cache, tokens, heads, capture=None):
    import numpy as np
    n = next(iter(cache.values())).shape[2]
    check(all(t.shape==(1,heads,n,64) for t in cache.values()), 'past shape')
    end = n+len(tokens)
    feed = dict(cache, input_ids=np.asarray([tokens],dtype='int64'),
                attention_mask=np.ones((1,end),dtype='int64'),
                position_ids=np.arange(n,end,dtype='int64').reshape(1,-1))
    output = dict(zip([o.name for o in session.get_outputs()],session.run(None,feed)))
    scores = output['logits'][0,-1]
    check(np.isfinite(scores).all(), 'invalid scores')
    full = {}
    for key,tensor in cache.items():
        value = output['present.'+key.split('.',1)[1]]
        check(value.shape==(1,heads,end,64) and value.dtype==tensor.dtype,
              'present shape or type')
        check(same(value[:,:,:n,:],tensor), 'altered past')
        full[key] = value
    if capture is not None:
        capture.append(scores.copy())
    return full,int(np.argmax(scores))


def same(a,b):
    import numpy as np
    return a.shape==b.shape and np.array_equal(a.view('uint32'),b.view('uint32'))


def mix(pair, n, source):
    """First letter selects two changed positions, second selects the shared digits."""
    import numpy as np
    letters,digits = source
    return {k:np.concatenate((t[:,:,:n+2,:],pair[digits][k][:,:,n+2:,:]),axis=2)
            for k,t in pair[letters].items()}


def prefill_pair(session,layout,item,mode):
    import numpy as np
    layers,heads,_ = layout
    keys = [x.name for x in session.get_inputs() if x.name.startswith('past_key_values.')]
    check(len(keys)==2*layers,'layout')
    n = len(item['tokens'])
    first = n-int(mode=='split')
    pair,base = {},{}
    for arm in ARMS:
        cache = {k:np.zeros((1,heads,0,64),dtype='float32') for k in keys}
        cache,choice = step(session,cache,item['tokens'][:first],heads)
        if first<n:
            cache,choice = step(session,cache,item['tokens'][first:],heads)
        base[arm] = [choice]
        for token in item[arm][:2]:
            cache,choice = step(session,cache,[token],heads)
            base[arm].append(choice)
        pair[arm] = cache
    check(all(same(pair['L'][k][:,:,:n,:],pair['R'][k][:,:,:n,:]) for k in keys),
          'prompt caches differ')
    return pair,base


def run(session,layout,item,mode):
    pair,base = prefill_pair(session,layout,item,mode)
    n,heads = len(item['tokens']),layout[1]
    values = []
    for j in range(1,10):
        token = item['L'][1+j]
        check(token==item['R'][1+j],'common digit')
        choices,new = {},{}
        for cell in CELLS:
            source = pair[cell[0]] if cell[0]==cell[1] else mix(pair,n,cell)
            cache,choices[cell] = step(session,source,[token],heads)
            if cell[0]==cell[1]:
                new[cell[0]] = cache
        pair = new
        values.append(choices)
    return dict(prefix=base, predictions=values)


def collect(qwen,smol,out):
    _,plan = prepare(qwen,smol)
    out.mkdir(exist_ok=True,parents=True)
    for m,path in [('qwen',qwen),('smol',smol)]:
        session,layout = session_for(m,path)
        for i in SELECT:
            dest = out/f'{m}-{i:03}.json'
            item = plan[i][m]
            if dest.exists():
                check(read(dest)['sha']==item['sha'],'different prompt')
                continue
            record = dict(sha=item['sha'])
            for mode in MODES:
                record[mode] = run(session,layout,item,mode)
            write_json(dest,record)
            print(m,i+1,flush=True)
        del session


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('qwen','smol','out'):
        parser.add_argument('--'+key,type=Path,required=True)
    collect(**vars(parser.parse_args()))
