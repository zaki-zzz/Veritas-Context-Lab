"""Recompute the fixed-length paired measurement with standard Python."""
import argparse
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re

from .budget import check, read
from .equal_patch import CELLS, SELECT
from .equal_run import ARMS, MODES, NAMES, pieces, prepare, targets
from .format_audit import DEST, encode
from .probes import digest
from .segment_audit import LIMITS, lines, validate_arm, validate_trace

ROOT = DEST.parent/'equal'
CASES = [(seed, answer, pos) for seed,answer in targets() if answer[:2] not in ('EB','FB')
         for pos in (0,50)]


def verify_item(item, result, m, answer, vocab):
    limit = LIMITS[m]
    ids = item['tokens']
    check(set(item)=={'tokens','sha',*ARMS} and type(ids) is list and 1<len(ids)<8192 and
          (m!='qwen' or len(ids)==246) and all(type(i) is int and 0<=i<limit for i in ids),
          'prompt IDs')
    check(set(result)=={'sha',*ARMS} and result['sha']==item['sha']==digest(ids),'identity')
    for arm in ARMS:
        validate_arm(dict(ids=item[arm],parts=pieces(answer,arm)), ' '+answer+'\n',
                     vocab,limit)
        validate_trace(result[arm],len(ids),13,limit)
    check(item['L'][2:]==item['R'][2:] and
          all(a!=b for a,b in zip(item['L'][:2],item['R'][:2])), 'boundary')
    for mode in MODES:
        check(result['L'][mode]['choices'][0]==result['R'][mode]['choices'][0],
              'initial choice drift')


def observation(i, seed, j, record):
    # Zero-based index 2 predicts digit one. Index 12 predicts the excluded newline.
    lf,ls,rf,rs = (record[a][mode]['choices'][2+j] for a in ARMS for mode in MODES)
    left,right = lf!=ls,rf!=rs
    return dict(prompt=i+1, seed=seed, given=j, L=left, R=right,
                changed=left!=right, full_id_change=lf!=rf, split_id_change=ls!=rs)


def summarize(rows):
    changed = [r for r in rows if r['changed']]
    seeds = sorted({r['seed'] for r in rows})
    total = len(rows)
    left = sum(r['L'] for r in rows)
    right = sum(r['R'] for r in rows)
    both = sum(r['L'] and r['R'] for r in rows)
    omit = {}
    for seed in seeds:
        kept = [r for r in rows if r['seed']!=seed]
        omit[str(seed)] = str(Fraction(sum(r['changed'] for r in kept),len(kept)))
    by_id = [r for r in rows if r['full_id_change'] or r['split_id_change']]
    return dict(positions=total, L_only=left-both, R_only=right-both, both=both,
                neither=total-left-right+both, changes=len(changed),
                affected_prompts=sorted({r['prompt'] for r in changed}),
                affected_seeds=sorted({r['seed'] for r in changed}),
                change_rate=str(Fraction(len(changed),total)),
                signed=str(Fraction(left-right,total)), omit=omit,
                ID_changes=dict(full=sum(r['full_id_change'] for r in rows),
                                split=sum(r['split_id_change'] for r in rows),
                                either=len(by_id),
                                stable_agreement=sum(not r['changed'] for r in by_id)))


def patch_check(result, patch, m):
    check(set(patch)=={'sha',*MODES} and patch['sha']==result['sha'],'patch identity')
    for mode in MODES:
        controls = {a:result[a][mode]['choices'][:3] for a in ARMS}
        data = patch[mode]
        check(set(data)=={'prefix','predictions'} and data['prefix']==controls,
              'prefix control')
        check(len(data['predictions'])==9,'digit coverage')
        for j,p in enumerate(data['predictions'],1):
            check(set(p)==set(CELLS) and all(type(t) is int and 0<=t<LIMITS[m]
                                             for t in p.values()), 'hybrid cells')
            check(all(p[a+a]==result[a][mode]['choices'][2+j] for a in ARMS),
                  'natural replay control')
            if j==1:
                check(p['LL']==p['LR'] and p['RL']==p['RR'],'empty history control')
    signatures = []
    for full,split in zip(*(patch[k]['predictions'] for k in MODES)):
        signatures.append(''.join(str(int(full[cell]!=split[cell])) for cell in CELLS))
    return signatures


def compute_model(plan, records, patches, m):
    check(len(plan)==len(records)==len(CASES)==68 and len(patches)==len(SELECT), 'coverage')
    check(len({p['text_sha'] for p in plan})==len({p[m]['sha'] for p in plan})==68, 'duplicate')
    rows,vocab = [],{}
    for i,(p,r,case) in enumerate(zip(plan,records,CASES)):
        check(set(p)=={'seed','expected','position','text_sha',*NAMES} and
              (p['seed'],p['expected'],p['position'])==case and
              re.fullmatch('[a-f0-9]{64}',p['text_sha']), 'plan order')
        verify_item(p[m],r,m,p['expected'],vocab)
        rows.extend(observation(i,p['seed'],j,r) for j in range(10))
    sig = {str(i+1):patch_check(records[i],p,m) for i,p in zip(SELECT,patches)}
    return dict(raw_sha=sha256(encode(records)).hexdigest(), paths=4*len(plan),
                choices=4*13*len(plan), later=summarize([r for r in rows if r['given']]),
                first=summarize(rows[::10]), patch=sig),rows


def audit(root=ROOT, source=None, patch=None, rebuilt=None):
    if source:
        plan = read(source/'inputs.json')
        check(plan==rebuilt,'input reconstruction')
    else:
        plan = lines(root/'inputs.jsonl')
    files = {'inputs.jsonl':encode(plan)}
    summary = dict(inputs_sha=sha256(files['inputs.jsonl']).hexdigest())
    for m in NAMES:
        if source:
            records = [read(source/m/f'{i:03}.json') for i in range(len(plan))]
            patches = [read(patch/f'{m}-{i:03}.json') for i in SELECT]
        else:
            records = lines(root/(m+'.jsonl'))
            patches = lines(root/(m+'-patch.jsonl'))
        summary[m],rows = compute_model(plan,records,patches,m)
        files[m+'.jsonl'] = encode(records)
        files[m+'-patch.jsonl'] = encode(patches)
        files[m+'-positions.jsonl'] = encode(rows)
    files['summary.json'] = (json.dumps(summary,indent=2)+'\n').encode('ascii')
    if source:
        root.mkdir(parents=True,exist_ok=True)
        for name,data in files.items():
            (root/name).write_bytes(data)
    for name,data in files.items():
        check((root/name).read_text('ascii').encode()==data,'changed '+name)
    return summary


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('qwen','smol','source','patch'):
        parser.add_argument('--'+key,type=Path)
    opts = vars(parser.parse_args())
    if any(opts.values()) and not all(opts.values()):
        parser.error('use qwen, smol, source and patch together')
    rebuilt = prepare(opts['qwen'],opts['smol'])[1] if opts['source'] else None
    result = audit(source=opts['source'],patch=opts['patch'],rebuilt=rebuilt)
    for model in NAMES:
        r = result[model]
        print(model,r['raw_sha'],r['later']['changes'],'/',r['later']['positions'])
