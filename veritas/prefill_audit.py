"""Audit paired prefill schedules, including the prior full-pass control."""
import argparse
from collections import Counter
from pathlib import Path

from . import budget_audit as prior
from .budget import check, read, rebuild, reference, write_json
from .prefill import LIMIT, ORDER, check_case, plan, schedule
from .width import WIDTHS

BASE = prior.BASE.parent / 'prefill'
FIELDS = ('predicted', 'exact', 'newline', 'eos', 'budget')


def design_ok(spec):
    original = read(prior.BASE / 'protocol.json')
    prior.design_ok(original)
    check(spec == dict(original, order=ORDER, conditions=list(schedule())),
          'different runtime, model or schedule')


def project(row):
    return {k:row[k] for k in FIELDS}


def prefix(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i
    return min(len(a), len(b))


def audit(root, baseline, model):
    spec = read(root / 'design.json')
    design_ok(spec)
    check(spec == plan(), 'runtime versions changed')
    old_spec, old_rows = prior.audit(baseline, model)
    check(old_spec == read(prior.BASE / 'protocol.json') and
          old_rows == read(prior.BASE / 'pairs.json'), 'baseline differs from prior export')
    controls = {}
    for i, m in enumerate(old_spec['conditions']):
        if m['limit'] == LIMIT:
            controls[m['sha']] = read(baseline / f'case-{i:03}.json')
    tok, probes = rebuild(model)
    check(len(list(root.glob('case-*.json'))) == len(spec['conditions']), 'case count')
    paired = {}
    for i, m in enumerate(spec['conditions']):
        r = read(root / f'case-{i:03}.json')
        key = m['sha']
        check_case(r, m, tok, probes[key])
        paired.setdefault(key, {})[m['first']] = r
    rows = []
    for key, runs in sorted(paired.items()):
        a, b = runs[246], runs[245]
        ids = a['token_ids']
        rows.append(dict(sha=key, full=project(a), split=project(b),
                         common_prefix=prefix(ids, b['token_ids']),
                         control_prefix=prefix(ids, controls[key]['token_ids'])))
    return spec, rows


def compare(a, b, n):
    shortest = min(a['predicted'], b['predicted'])
    check(type(n) is int and 0 <= n <= shortest, 'invalid prefix')
    if n == shortest:
        check(a == b, 'same token prefix cannot have different stops or scores')
    return n == shortest


def summarize(rows):
    prior.verify()
    old = {r['sha']:project(r['long']) for r in read(prior.BASE / 'pairs.json')}
    inputs = reference()
    groups = {str(w):Counter() for w in WIDTHS}
    for row in rows:
        check(set(row) == {'sha','full','split','common_prefix','control_prefix'}
              and row['sha'] in inputs, 'unknown, duplicate or malformed pair')
        record = inputs.pop(row['sha'])
        full, split, control = row['full'], row['split'], old[row['sha']]
        for arm in (full, split):
            check(set(arm) == set(FIELDS) and type(arm['predicted']) is int and
                  all(type(arm[k]) is bool for k in FIELDS[1:]), 'wrong fields')
            check(0 < arm['predicted'] <= LIMIT and arm['budget'] == (arm['predicted'] == LIMIT)
                  and (arm['budget'] or arm['newline'] or arm['eos'])
                  and not (arm['newline'] and arm['eos']), 'invalid stop')
        equal = compare(full, split, row['common_prefix'])
        repeat = compare(full, control, row['control_prefix'])
        c = groups[str(record['width'])]
        a, b = full['exact'], split['exact']
        c.update(pairs=1, full_exact=a, split_exact=b, both=a and b,
                 full_only=a and not b, split_only=b and not a, neither=not (a or b),
                 first_equal=row['common_prefix'] > 0, identical=equal,
                 control_identical=repeat, control_score_equal=a == control['exact'],
                 control_stop_equal=all(full[k] == control[k] for k in FIELDS if k != 'exact'))
        for name, arm in [('full', full), ('split', split)]:
            for flag in ('newline','eos','budget'):
                c[name + '_' + flag] += arm[flag]
    check(not inputs, 'incomplete paired export')
    total = Counter()
    for c in groups.values():
        total.update(c)
    return dict(by_width=groups, total=total)


def verify(root=BASE):
    design_ok(read(root / 'protocol.json'))
    result = summarize(read(root / 'pairs.json'))
    check(result == read(root / 'summary.json'), 'inconsistent counts')
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('model','raw','baseline','export'):
        p.add_argument('--' + name, type=Path)
    args = p.parse_args()
    if not any(vars(args).values()):
        print(verify()['total'])
        return
    if not (args.raw and args.baseline and args.model):
        p.error('raw audit needs --raw, --baseline and --model')
    spec, rows = audit(args.raw, args.baseline, args.model)
    summary = summarize(rows)
    if args.export:
        args.export.mkdir(parents=True, exist_ok=False)
        for name, obj in [('protocol',spec), ('pairs',rows), ('summary',summary)]:
            write_json(args.export / (name+'.json'), obj)
        verify(args.export)
    print(summary['total'])


if __name__ == '__main__':
    main()
