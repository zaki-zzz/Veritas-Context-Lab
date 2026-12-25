"""Offline bilingual explorer and exploratory first-boundary checks."""
import argparse
from collections import Counter
import json

from .budget import check
from .format_audit import DEST, NAMES, MODES
from .segment_audit import ARMS, COHORTS, ROOT, audit, contrast, lines
from .segment_run import match


def partition(rows, model, first):
    """Remove the earliest available offset per prompt, not necessarily character one."""
    subset = []
    for r in rows:
        if not all(r[m]['changed'] for m in NAMES):
            continue
        offsets = r['offsets'][:1] if first else r['offsets'][1:]
        check(offsets, 'no later shared boundary')
        filtered = {k: [v for v in r[model][k] if v in offsets] for k in ARMS}
        subset.append(dict(seed=r['seed'], offsets=offsets, **{model: filtered}))
    return contrast(subset, model, 'space', 'separate', {r['seed'] for r in rows})


def make_view(cohort):
    info = audit(cohort)
    plan, records = (lines(ROOT/cohort/f'{name}.jsonl') for name in ['inputs', 'positions'])
    raw = {m: lines(ROOT/cohort/(m+'.jsonl')) for m in NAMES}
    old = {m: lines(DEST/(m+'.jsonl')) for m in NAMES}
    rows = []
    for i, spec in enumerate(plan):
        offsets, ix = match(spec)
        row = dict(seed=spec['seed'], width=spec['width'], position=spec['position'],
                   code=spec['expected'], origin=spec['source'], offsets=offsets,
                   eligible=all(records[i][m]['changed'] for m in NAMES))
        for m in NAMES:
            row[m] = {}
            traces = dict(raw[m][i])
            if spec['source'] is not None:
                base = old[m][spec['source']]
                traces.update(bare=base['bare'], space=base['space'])
            traces.setdefault('separate', traces['space'])
            for a in ARMS:
                arm = spec[m][a]
                columns = []
                for offset in offsets:
                    j = ix[m, a][offset]
                    cols = [j, arm['ids'][j]]+[traces[a][mode]['choices'][j] for mode in MODES]
                    check((cols[2] != cols[3]) == (offset in records[i][m][a]), 'display alignment')
                    columns.append(cols)
                row[m][a] = dict(parts=arm['parts'][:-1], columns=columns)
        rows.append(row)
    extra = {}
    for m in NAMES:
        extra[m] = dict(first=partition(records, m, True), later=partition(records, m, False))
        check(extra[m]['first']['positions']+extra[m]['later']['positions'] ==
              info[m]['contrasts']['B-C']['positions'], 'partition')
        cells = Counter()
        for row in rows:
            if not row['eligible']:
                continue
            for b, c in zip(row[m]['space']['columns'], row[m]['separate']['columns']):
                check(b[1] == c[1], 'display target mismatch')
                cells[('full' if b[2] != c[2] else '-')+('split' if b[3] != c[3] else '-')] += 1
        extra[m]['changed_choice'] = dict(cells)
    return dict(rows=rows, info=info, exploratory=extra)


def build(cohorts, write=False):
    data = {name: make_view(name) for name in cohorts}
    script = 'const cohorts='+json.dumps(data, separators=(',', ':')).replace('<', r'\u003c')+'\n'
    dest = ROOT/'data.js'
    if write:
        dest.write_bytes(script.encode('ascii'))
    check(dest.read_text('ascii') == script, 'stale segmentation display')
    return data


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--development-only', action='store_true')
    cli.add_argument('--write', action='store_true')
    opt = cli.parse_args()
    report = build(['development'] if opt.development_only else COHORTS, opt.write)
    for name, result in report.items():
        for model, part in result['exploratory'].items():
            print(name, model, part['changed_choice'])
            for group in ('first', 'later'):
                c = part[group]
                print(group, c['positions'], c['cells'], c['difference'], c['low'], c['high'])
