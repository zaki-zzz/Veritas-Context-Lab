"""Check all directed L to R single-region substitutions on the binary cube."""
from collections import Counter
from .budget import check
from .equal_patch import MODES, CELLS


def analyze(raw, control):
    check(set(raw)==set(MODES),'schedule coverage')
    full,split = [raw[m]['choices'] for m in MODES]
    for m,ids in zip(MODES,(full,split)):
        record = raw[m]
        check(set(record)=={'sha','decoded','choices'} and record['sha']==control['sha'],
              'cube prompt')
        check(len(ids)==512 and all(type(i) is int and 0<=i<151936 for i in ids),
              'cube coverage')
        check(set(ids)<={21,198} and record['decoded']==
              {str(i):{21:'6',198:'\n'}[i] for i in set(ids)},'case vocabulary')
        check({c:ids[x] for c,x in zip(CELLS,[0,510,1,511])}==control[m]['predictions'][8],
              'cube corners')
    flags = [a!=b for a,b in zip(full,split)]
    edges = []
    for bit in range(9):
        delta = 1<<bit
        pairs = [(i,i+delta) for i in range(512) if not i&delta]
        edges.append(dict(bit=bit, changed=sum(flags[a]!=flags[b] for a,b in pairs),
                          gained=sum(not flags[a] and flags[b] for a,b in pairs),
                          lost=sum(flags[a] and not flags[b] for a,b in pairs),
                          full_id=sum(full[a]!=full[b] for a,b in pairs),
                          split_id=sum(split[a]!=split[b] for a,b in pairs)))
    return dict(states=len(flags), disagree=sum(flags), edges=edges,
                choices=dict(Counter(f'{a}/{b}' for a,b in zip(full,split))))
