"""Check both directions against the public controls and score every replay."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

from . import budget, family, holdout
from .budget import check, read
from .family_audit import BASE as SMOL
from .holdout_audit import BASE as QWEN
from .prefill import LIMIT
from .prefill_audit import prefix, project

BASE = SMOL.parent/'replay'
NAMES = ('qwen', 'smol')
MODES = ('full', 'split')


def control_digest(rows):
    triples = sorted([row['sha'], row['size']-(mode == 'split'), row[mode]['token_ids']]
                     for row in rows for mode in MODES)
    return sha256(json.dumps(triples, separators=(',', ':')).encode('ascii')).hexdigest()


def check_arm(name, pair, mode, key, tok):
    arm = pair[key]
    fields = {'token_ids', 'cache_lengths', 'predicted', 'decoded',
              'exact', 'eos', 'newline', 'budget'}
    if key != mode:
        fields.add('overrides')
    check(set(arm) == fields, 'trace fields')
    size, ids = pair['size'], arm['token_ids']
    ends, vocab = (budget.ENDS, 151936) if name == 'qwen' else ((2,), 49152)
    n = len(ids)
    check(1 <= n <= LIMIT and all(type(x) is int and 0 <= x < vocab for x in ids), 'token IDs')
    check(type(arm['predicted']) is int and arm['predicted'] == n, 'length')
    trace = ([size-1] if mode == 'split' else []) + list(range(size, size+n))
    check(arm['cache_lengths'] == trace, 'cache lengths')
    text = arm['decoded']
    eos = ids[-1] in ends
    check(not any(x in ends for x in ids[:-1]), 'earlier EOS')
    check(arm['eos'] is eos and arm['budget'] is (n == LIMIT)
          and arm['newline'] is ('\n' in text) and (eos or n == LIMIT or '\n' in text), 'stop')
    check(arm['exact'] is (text.partition('\n')[0].strip() == pair['expected']), 'score')
    if tok is not None:
        for i in range(1, n):
            check('\n' not in tok.decode(ids[:i], skip_special_tokens=False), 'early newline')
        check(tok.decode(ids[:-1] if eos else ids, skip_special_tokens=False) == text, 'text')
    return vocab


def direction(name, pair, mode, other, t, tok=None):
    a, b = pair[mode], pair[other]
    one, path = pair[mode+'_once'], pair[mode+'_path']
    for key in (mode+'_once', mode+'_path'):
        vocab = check_arm(name, pair, mode, key, tok)
    target, ids = b['token_ids'], one['token_ids']
    check(ids[:t] == target[:t], 'first forced ID')
    check(path['token_ids'] == target and path['decoded'] == b['decoded'], 'path mismatch')
    steps = path['overrides']
    check(steps and one['overrides'] == steps[:1] == [[t, a['token_ids'][t-1]]], 'first mismatch')
    check(all(type(j) is int and type(x) is int for j, x in one['overrides']), 'single edit types')
    prior = 0
    for j, proposed in steps:
        check(type(j) is int and prior < j <= len(target) and type(proposed) is int and
              0 <= proposed < vocab and target[j-1] != proposed, 'invalid intervention')
        prior = j
    if len(steps) == 1:
        check(ids == target and one['decoded'] == b['decoded'], 'single substitution disagrees')
    else:
        j, proposed = steps[1]
        check(prefix(ids, target) == j-1 and len(ids) >= j and ids[j-1] == proposed,
              'second mismatch disagrees with free continuation')
    return dict(sha=pair['sha'], recipient=mode, first=t, forced=len(steps),
                continued=t < len(target), matched=ids == target,
                original=a['exact'], donor=b['exact'], after=one['exact'])


def audit_pair(name, row, original, tok=None):
    check(row['sha'] == original['sha'] and row['size'] == original.get('size', 246)
          and re.fullmatch('[0-9A-F]{12}', row['expected']), 'input or target')
    fields = {'sha', 'size', 'expected', 'full', 'split'}
    for mode in MODES:
        check_arm(name, row, mode, mode, tok)
        check(project(row[mode]) == original[mode], 'different natural result')
    a, b = (row[m]['token_ids'] for m in MODES)
    common = prefix(a, b)
    t = 0 if a == b else common + 1
    check(common == original['common_prefix'] and t == original['step'] and
          t <= min(len(a), len(b)), 'different divergence')
    if t:
        fields.update(m+s for m in MODES for s in ('_once', '_path'))
    else:
        check(row['full']['decoded'] == row['split']['decoded'], 'inconsistent decode')
    check(set(row) == fields, 'missing or unexpected arms')
    return [direction(name, row, m, o, t, tok) for m, o in (MODES, MODES[::-1])] if t else []


def tally(directions):
    steps = Counter(d['forced'] for d in directions)
    result = dict(directions=len(directions), matched=sum(d['matched'] for d in directions),
                  interventions={str(k): steps[k] for k in sorted(steps)})
    for a, b, label in [(False, True, 'wrong_to_correct'), (True, False, 'correct_to_wrong'),
                        (False, False, 'both_wrong'), (True, True, 'both_correct')]:
        group = [d for d in directions if d['original'] == a and d['donor'] == b]
        result[label] = dict(n=len(group), score_changed=sum(d['after'] != a for d in group),
                             matched=sum(d['matched'] for d in group))
    return result


def summarize(name, rows, tok=None):
    controls = read((QWEN if name == 'qwen' else SMOL)/'pairs.json')
    check(len(rows) == len(controls) == 120, 'coverage')
    if name == 'smol':
        from .host_tokens import REFERENCE
        check(control_digest(rows) == REFERENCE, 'SmolLM2 control IDs differ across hosts')
    details = [d for r, c in zip(rows, controls) for d in audit_pair(name, r, c, tok)]
    return dict(pairs=len(rows), divergent=len(details)//2, controls_sha256=control_digest(rows),
                control_ids=sum(len(r[m]['token_ids']) for r in rows for m in MODES),
                all=tally(details), continuing=tally([d for d in details if d['continued']]),
                terminal=tally([d for d in details if not d['continued']]))


def compact(rows):
    return ''.join(json.dumps(r, separators=(',', ':'))+'\n' for r in rows)


def verify(folder=BASE):
    summary, labels = {}, []
    for name in NAMES:
        text = (folder/(name+'.jsonl')).read_text('utf8')
        rows = [json.loads(line) for line in text.splitlines()]
        check(text == compact(rows), 'noncanonical file')
        labels.append([r['expected'] for r in rows])
        summary[name] = summarize(name, rows)
        summary[name]['file_sha256'] = sha256(text.encode()).hexdigest()
    check(labels[0] == labels[1] and set(Counter(labels[0]).values()) == {2}, 'target drift')
    check(read(folder/'summary.json') == summary, 'summary drift')
    return summary


def export(qwen, smol, raw, out):
    out.mkdir(exist_ok=True, parents=True)
    results = {}
    for name in NAMES:
        folder = raw/('replay-'+name)
        tok, prompts, design = holdout.prepare(qwen) if name == 'qwen' else family.inputs(qwen, smol)
        check(read(folder/'protocol.json') == design, 'protocol')
        check(len(list(folder.glob('pair-*.json'))) == 120, 'incomplete')
        rows = [read(folder/f'pair-{i:03}.json') for i in range(120)]
        for r in rows:
            check(prompts[r['sha']].expected == r['expected'], 'wrong target')
        stats = summarize(name, rows, tok)
        blob = compact(rows).encode()
        (out/(name+'.jsonl')).write_bytes(blob)
        results[name] = dict(**stats, file_sha256=sha256(blob).hexdigest())
    (out/'summary.json').write_bytes((json.dumps(results, indent=2)+'\n').encode())
    return verify(out)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ('qwen', 'smol', 'raw', 'out'):
        cli.add_argument('--'+arg, type=Path, required=True)
    print(export(**vars(cli.parse_args())))
