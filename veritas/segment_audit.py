"""Rebuild disjoint cohort estimates, including rows with no extra inference."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import mean

from .budget import check, read
from .format_audit import DEST, QWEN, MODES, NAMES, encode, verify as verify_format
from .probes import code
from .segment_run import ARMS, match, prepare, unique

ROOT = DEST.parent/'segment'
COHORTS = {'development': 0, 'fresh': 120}
LIMITS = dict(qwen=151936, smol=49152)


def lines(path):
    return [json.loads(s) for s in path.read_text('ascii').splitlines()]


def validate_arm(arm, text, vocab, limit):
    ids, parts = arm['ids'], arm['parts']
    check(set(arm) == {'ids', 'parts'} and type(ids) is list and type(parts) is list
          and len(ids) == len(parts) and all(type(p) is str and p for p in parts)
          and ''.join(parts) == text and parts[-1] == '\n', 'decoded prefix')
    for token, part in zip(ids, parts):
        check(type(token) is int and 0 <= token < limit, 'target out of bounds')
        check(vocab.setdefault(token, part) == part, 'inconsistent token text')


def validate_trace(trace, n, length, limit):
    check(set(trace) == set(MODES), 'missing prefill mode')
    for mode in MODES:
        t = trace[mode]
        check(set(t) == {'choices', 'cache'}, 'trace keys')
        check(len(t['choices']) == length and
              all(type(x) is int and 0 <= x < limit for x in t['choices']), 'invalid choice')
        expected = ([n-1] if mode == 'split' else []) + list(range(n, n+length))
        check(t['cache'] == expected and all(type(x) is int for x in t['cache']), 'cache drift')


def measure(row, records, old, vocab):
    offsets, ix = match(row)
    check(offsets == row['offsets'], 'alignment drift')
    result = {k: row[k] for k in ('seed', 'width', 'position', 'expected', 'offsets')}
    for m in NAMES:
        model, raw = row[m], records[m]
        n = model['size']
        check(type(n) is int and 1 < n < 8192 and (m != 'qwen' or n == 246), 'size')
        check(set(model) == {'sha', 'size', *ARMS} and re.fullmatch('[0-9a-f]{64}', model['sha'])
              and raw['sha'] == model['sha'], 'prompt identity')
        check(set(raw) == {'sha', *unique(row, m)}, 'duplicate or missing inference')
        traces = dict(raw)
        separate = model['separate']
        check(separate['parts'] == [' ']+model['bare']['parts'] and
              separate['ids'][1:] == model['bare']['ids'], 'space must be a separate token')
        changed = model['space']['ids'] != separate['ids']
        if row['source'] is not None:
            control = old[m][row['source']]
            check(model['sha'] == control['sha'], 'legacy identity')
            for a in ('bare', 'space'):
                check(all(control[a][k] == model[a][k] for k in ('ids', 'parts')), 'legacy targets')
                traces[a] = {mode: control[a][mode] for mode in MODES}
        if not changed:
            traces['separate'] = traces['space']
        out = dict(changed=changed)
        for a in ARMS:
            text = ('' if a == 'bare' else ' ')+row['expected']+'\n'
            validate_arm(model[a], text, vocab[m], LIMITS[m])
            validate_trace(traces[a], n, len(model[a]['ids']), LIMITS[m])
            left, right = (traces[a][k]['choices'] for k in MODES)
            out[a] = [j for j in offsets if left[ix[m, a][j]] != right[ix[m, a][j]]]
            for mode in MODES:
                check(traces[a][mode]['choices'][0] == traces['bare'][mode]['choices'][0],
                      'unforced first choice differs')
        for mode in MODES:
            # Until the first different prescribed ID the complete input history agrees.
            for i, token in enumerate(separate['ids']):
                check(traces['space'][mode]['choices'][i] == traces['separate'][mode]['choices'][i],
                      'identical past, different choice')
                if token != model['space']['ids'][i]:
                    break
        result[m] = out
    return result


def contrast(rows, model, a, b, seeds=None):
    check(rows, 'empty contrast')
    rates = lambda arm: [Fraction(len(r[model][arm]), len(r['offsets'])) for r in rows]
    left, right = rates(a), rates(b)
    delta = [x-y for x, y in zip(left, right)]
    omit = {s: str(mean(d for d, r in zip(delta, rows) if r['seed'] != s))
            for s in sorted(seeds or {r['seed'] for r in rows})}
    changes = [Fraction(v) for v in omit.values()]
    counts = Counter()
    for r in rows:
        l, h = (set(r[model][arm]) for arm in (a, b))
        counts.update(left_only=len(l-h), right_only=len(h-l), both=len(l & h),
                      neither=len(r['offsets'])-len(l | h))
    return dict(prompts=len(rows), positions=sum(counts.values()), cells=dict(counts),
                left=str(mean(left)), right=str(mean(right)), difference=str(mean(delta)),
                more=sum(d > 0 for d in delta), fewer=sum(d < 0 for d in delta),
                tied=delta.count(0), omit=omit, low=str(min(changes)), high=str(max(changes)))


def summarize(rows, model):
    chosen = [r for r in rows if all(r[m]['changed'] for m in NAMES)]
    result = {}
    for key, subset, a, b in [
            ('B-C', chosen, 'space', 'separate'), ('C-A', chosen, 'separate', 'bare'),
            ('B-A:selected', chosen, 'space', 'bare'), ('B-A:all', rows, 'space', 'bare')]:
        result[key] = contrast(subset, model, a, b, {r['seed'] for r in rows})
    change = lambda key: Fraction(result[key]['difference'])
    check(change('B-C')+change('C-A') == change('B-A:selected'), 'decomposition')
    return result


def compute(cohort, plan, raw):
    verify_format()
    old = {m: lines(DEST/(m+'.jsonl')) for m in NAMES}
    check(len(plan) == 120 and all(len(raw[m]) == 120 for m in NAMES), 'coverage')
    start = 2001 if cohort == 'development' else 3001
    expected = {(s, p, w) for s in range(start, start+20) for p in (0, 50) for w in (8, 10, 12)}
    check({(r['seed'], r['position'], r['width']) for r in plan} == expected, 'grid')
    check(len({r['text_sha'] for r in plan}) == 120 and
          all(re.fullmatch('[0-9a-f]{64}', r['text_sha']) for r in plan), 'text identity')
    check(len({r['expected'] for r in plan}) == 60 and
          len({(r['seed'], r['width'], r['expected']) for r in plan}) == 60, 'answer count')
    check({r['source'] for r in plan} == (set(range(120)) if start == 2001 else {None}), 'origins')
    prior = read(QWEN/'pairs.json')
    rows, vocab = [], {m: {} for m in NAMES}
    for i, row in enumerate(plan):
        if row['source'] is not None:
            control = prior[row['source']]
            check(all(control[k] == row[k] for k in ('seed', 'width', 'position', 'index')),
                  'source metadata')
        check(type(row['index']) is int and 0 <= row['index'] < 2048 and
              code(row['seed'], 1, 'width', row['index']) == row['expected'], 'answer')
        check(len(row['qwen']['bare']['ids']) == row['width']+1, 'width')
        rows.append(measure(row, {m: raw[m][i] for m in NAMES}, old, vocab))
    result = dict(cohort=cohort, prompts=len(rows), digits=sum(r['expected'][0].isdigit() for r in rows),
                  exceptions=[i for i, r in enumerate(rows) if any(
                      r[m]['changed'] == r['expected'][0].isdigit() for m in NAMES)],
                  inputs_sha=sha256(encode(plan)).hexdigest())
    for m in NAMES:
        traces = [r[a][mode] for r in raw[m] for a in ARMS if a in r for mode in MODES]
        result[m] = dict(raw_sha=sha256(encode(raw[m])).hexdigest(), paths=len(traces),
                         choices=sum(len(t['choices']) for t in traces), contrasts=summarize(rows, m))
    return result, rows


def audit(cohort, source=None, root=ROOT, prepared=None):
    folder = root/cohort
    if source is not None:
        start = COHORTS[cohort]
        inputs = read(source/'inputs.json')
        check(prepared is not None and inputs == prepared, 'reconstruction mismatch')
        plan = inputs[start:start+120]
        raw = {m: [read(source/m/f'{i:03}.json') for i in range(start, start+120)] for m in NAMES}
    else:
        plan = lines(folder/'inputs.jsonl')
        raw = {m: lines(folder/(m+'.jsonl')) for m in NAMES}
    info, rows = compute(cohort, plan, raw)
    files = {'inputs.jsonl': encode(plan), 'positions.jsonl': encode(rows),
             'summary.json': (json.dumps(info, indent=2)+'\n').encode(),
             **{m+'.jsonl': encode(raw[m]) for m in NAMES}}
    if source is not None:
        folder.mkdir(parents=True, exist_ok=True)
        for name, content in files.items():
            (folder/name).write_bytes(content)
    for name, content in files.items():
        check((folder/name).read_text('ascii').encode() == content, 'changed '+name)
    return info


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ('source', 'qwen', 'smol'):
        parser.add_argument('--'+k, type=Path)
    parser.add_argument('--cohort', choices=COHORTS)
    args = parser.parse_args()
    paths = (args.source, args.qwen, args.smol)
    if any(paths) and not all(paths):
        parser.error('use source, qwen and smol together')
    rebuilt = [r for r, _ in prepare(args.qwen, args.smol)[1]] if args.source else None
    for cohort in ([args.cohort] if args.cohort else COHORTS):
        info = audit(cohort, args.source, prepared=rebuilt)
        for model in NAMES:
            result = info[model]
            print(cohort, model, result['raw_sha'], result['paths'], result['choices'])
            for key, c in result['contrasts'].items():
                print(key, *(round(100*float(Fraction(c[f])), 4)
                             for f in ('left', 'right', 'difference', 'low', 'high')))
