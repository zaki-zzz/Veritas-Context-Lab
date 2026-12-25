"""Reconcile every greedy trajectory with the input digest and exported score."""
import argparse
from collections import Counter
from pathlib import Path
import re

from .budget import (FILES, LIMITS, ORDER, REVISION, SOURCE, check, read,
                     rebuild, reference, schedule, validate, write_json)
from .width import WIDTHS

BASE = Path(__file__).resolve().parents[1]/'results/budget'
OBS = {'predicted','newline','budget','eos','exact','starts_correct'}


def design_ok(spec):
    keys = ('ort','tokenizers','numpy')
    check(all(re.fullmatch(r'\d+\.\d+\.\d+',spec[k]) for k in keys), 'unexpected versions')
    check(spec == dict(schema=1,source=SOURCE,revision=REVISION,files=FILES,order=ORDER,
          cpu_threads=5,conditions=list(schedule()),**{k:spec[k] for k in keys}), 'design differs')


def audit(root, model):
    spec = read(root/'design.json')
    design_ok(spec)
    tokenizer, rebuilt = rebuild(model)
    paired = {}
    check(len(list(root.glob('case-*.json'))) == len(spec['conditions']), 'case count')
    for i,m in enumerate(schedule()):
        r = read(root/f'case-{i:03}.json')
        validate(r, m, tokenizer, rebuilt[m['sha']])
        # Exploratory diagnostic, evaluated after the strict score is validated.
        visible = r['decoded'].split('\n',1)[0].strip()
        r['starts_correct'] = visible.startswith(rebuilt[m['sha']].expected)
        paired.setdefault(m['sha'],{})[m['limit']] = r
    rows = []
    for key,records in sorted(paired.items()):
        a,b = (records[x] for x in LIMITS)
        prefix = next((i for i,(x,y) in enumerate(zip(a['token_ids'],b['token_ids']))
                       if x!=y), min(a['predicted'],b['predicted']))
        def public(row):
            return {k:row[k] for k in sorted(OBS)}
        rows.append(dict(sha=key,common_prefix=prefix,short=public(a),long=public(b)))
    return spec,rows


def summarize(rows):
    inputs = reference()
    groups = {str(w):Counter() for w in WIDTHS}
    for r in rows:
        check(set(r)=={'sha','common_prefix','short','long'} and r['sha'] in inputs,
              'missing digest, duplicate input or unknown fields')
        old = inputs.pop(r['sha'])
        a,b = r['short'],r['long']
        for x,n in zip((a,b),LIMITS):
            check(set(x)==OBS and all(type(x[k]) is bool for k in OBS-{'predicted'}),
                  'invalid response fields')
            check(not x['exact'] or x['starts_correct'], 'inconsistent prefix')
            check(type(x['predicted']) is int and 0<x['predicted']<=n and
                  x['budget']==(x['predicted']==n) and (x['budget'] or x['newline'] or x['eos'])
                  and not(x['eos'] and x['newline']), 'bad stop or length')
        shortest=min(a['predicted'],b['predicted'])
        check(type(r['common_prefix']) is int and 0<=r['common_prefix']<=shortest,'bad prefix')
        equal=r['common_prefix']==shortest
        if equal:
            check(a['predicted']==min(10,b['predicted']), 'impossible stop on shared prefix')
            if a['predicted']==b['predicted']:
                check(all(a[k]==b[k] for k in ('newline','exact','eos','starts_correct')), 'identical IDs disagree')
            else:
                check(not a['newline'] and not a['eos'],'divergent stop on shared prefix')
        if equal and a['exact']:
            check(b['starts_correct'], 'correct code lost from common prefix')
        c=groups[str(old['width'])]
        c.update(short_prefix=a['starts_correct'], long_prefix=b['starts_correct'],
                 pairs=1,short_exact=a['exact'],long_exact=b['exact'],
                 both=a['exact'] and b['exact'],short_only=a['exact'] and not b['exact'],
                 long_only=b['exact'] and not a['exact'],neither=not(a['exact'] or b['exact']),
                 short_budget=a['budget'],long_budget=b['budget'],prefix_equal=equal,
                 short_newline=a['newline'],long_newline=b['newline'],
                 short_eos=a['eos'],long_eos=b['eos'],
                 short_correct_early=a['exact'] and not a['budget'],
                 short_correct_at_newline=a['exact'] and a['budget'] and a['newline'],
                 short_correct_at_no_newline=a['exact'] and a['budget'] and not a['newline'])
        for arm,other,current in [('short',old['small'],a),('long',old['large'],b)]:
            outcome = ('both' if other['exact'] and current['exact'] else
                       'old_only' if other['exact'] else 'new_only' if current['exact'] else 'neither')
            c[arm+'_'+outcome+'_cross'] += 1
    check(not inputs, 'incomplete pairs')
    total=Counter()
    for c in groups.values():
        total.update(c)
    return dict(by_width=groups,total=total)


def verify(root=BASE):
    design_ok(read(root/'protocol.json'))
    result=summarize(read(root/'pairs.json'))
    check(read(root/'summary.json')==result,'count mismatch')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('model','raw','export'):
        p.add_argument('--'+arg,type=Path)
    args=p.parse_args()
    if not any(vars(args).values()):
        print(verify()['total'])
        return
    if not args.raw or not args.model:
        p.error('--model and --raw must be supplied together')
    spec,rows=audit(args.raw,args.model)
    summary=summarize(rows)
    if args.export:
        args.export.mkdir(parents=True,exist_ok=False)
        for name,data in (('pairs',rows),('summary',summary),('protocol',spec)):
            write_json(args.export/(name+'.json'),data)
        verify(args.export)
    print(summary['total'])


if __name__=='__main__':
    main()
