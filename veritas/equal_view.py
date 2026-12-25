"""Package validated measurements for the bilingual viewer. No network."""
import argparse
import json
from math import isfinite
from pathlib import Path
import re

from .budget import check, read
from .format_audit import SMOL
from .equal_audit import audit, ROOT, lines, NAMES
from .equal_edges import analyze
from .equal_patch import CELLS, SELECT, MODES


def margins(row,patch):
    check(row['sha']==patch['sha'] and len(row['scores'])==9,'score identity')
    for j,cells in enumerate(row['scores']):
        check(set(cells)==set(CELLS),'score cells')
        for c,t in cells.items():
            check(set(t)=={'max_abs','argmax_abs',*MODES} and 0<=t['argmax_abs']<151936
                  and isfinite(t['max_abs']) and t['max_abs']>=0,'logit difference')
            for mode in MODES:
                v = t[mode]
                check(set(v)=={'ids','logits','digest','six_minus_newline'} and
                      len(set(v['ids']))==len(v['ids'])==2 and
                      all(type(a) is int and 0<=a<151936 for a in v['ids']) and
                      v['ids'][0]==patch[mode]['predictions'][j][c] and
                      re.fullmatch('[a-f0-9]{64}',v['digest']),'score control')
                a,b = v['logits']
                check(isfinite(a) and isfinite(b) and a>=b and isfinite(v['six_minus_newline']),
                      'invalid margin')
                if set(v['ids'])=={21,198}:
                    check(v['six_minus_newline']==(a-b if v['ids'][0]==21 else b-a),'score sign')
                if t['full']['ids'][0]!=t['split']['ids'][0]:
                    check(a-b<=2*t['max_abs'],'margin too wide')
            check(abs(t['full']['six_minus_newline']-t['split']['six_minus_newline'])
                  <=2*t['max_abs'],'logit difference bound')
        if j==0:
            check(cells['LL']==cells['LR'] and cells['RL']==cells['RR'],'empty past scores')


def package(cube,scores,patch):
    result = analyze(cube,patch[0])
    check(len(scores)==2,'score coverage')
    for row,p in zip(scores,patch):
        margins(row,p)
    return result


def build(cube_dir=None,score_dir=None,write=False,root=ROOT):
    info = audit(root)
    host = read(root/'ubuntu.json')
    spec = read(SMOL/'setup.json')
    check(host['export']=='smol' and host['rows']==68 and
          all(host[k]==info['smol'][k] for k in ('paths','choices','raw_sha')) and
          all(host[k]==spec[k] for k in ('numpy','tokenizers','ort')), 'Ubuntu mismatch')
    patches = {m:lines(root/(m+'-patch.jsonl')) for m in NAMES}
    if cube_dir is not None:
        cube = {mode:read(cube_dir/(mode+'.json')) for mode in MODES}
        scores = [read(score_dir/f'{i}.json') for i in (0,1)]
    else:
        cube = read(root/'cube.json')
        scores = read(root/'scores.json')
    summary = package(cube,scores,patches['qwen'])
    plan = lines(root/'inputs.jsonl')
    raw = {m:lines(root/(m+'.jsonl')) for m in NAMES}
    rows = []
    for i,p in enumerate(plan):
        row = dict(code=p['expected'],seed=p['seed'],position=p['position'])
        for m in NAMES:
            r = raw[m][i]
            row[m] = dict(size=len(p[m]['tokens']),ids=[p[m]['L'],p[m]['R']],
                          choices=[r[a][mode]['choices'] for a in ('L','R') for mode in MODES])
        rows.append(row)
    data = dict(rows=rows, patches=patches, selected=[i+1 for i in SELECT],
                scores=scores, cube=cube, edges=summary['edges'])
    files = {k+'.json':json.dumps(v,indent=2)+'\n' for k,v in
             [('cube',cube),('scores',scores),('edges',summary)]}
    files['data.js'] = 'const measured='+json.dumps(data,separators=(',',':')).replace('<',r'\u003c')+'\n'
    for name,text in files.items():
        if write:
            (root/name).write_bytes(text.encode('ascii'))
        check((root/name).read_text('ascii')==text,'stale '+name)
    return summary,info


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--cube',type=Path)
    cli.add_argument('--scores',type=Path)
    cli.add_argument('--write',action='store_true')
    args = cli.parse_args()
    if bool(args.cube)!=bool(args.scores):
        cli.error('supply both cube and scores or neither')
    print(build(args.cube,args.scores,args.write)[0])
