"""Rebuild character-aligned comparisons. No inference libraries needed to verify."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean

from . import family_audit, replay_audit
from .budget import check, read
from .format_targets import report as targets
from .replay_audit import BASE, MODES, NAMES, QWEN, SMOL

FORMS = ('bare', 'space')
DEST = BASE/'format'


def encode(rows):
    return ''.join(json.dumps(r, sort_keys=True, separators=(',', ':'), ensure_ascii=True)+'\n'
                   for r in rows).encode('ascii')


def baseline():
    family_audit.verify()
    replay_audit.verify()
    models = {m: [json.loads(line) for line in (BASE/(m+'.jsonl')).read_text('utf8').splitlines()]
              for m in NAMES}
    return models, read(QWEN/'pairs.json')


def validate(row, ref, name, vocab, tok=None):
    check(set(row) == {'sha', *FORMS} and row['sha'] == ref['sha'], 'input/order drift')
    maximum = {'qwen': 151936, 'smol': 49152}[name]
    for form, lead in zip(FORMS, ('', ' ')):
        arm = row[form]
        check(set(arm) == {'ids', 'parts', *MODES}, 'unexpected condition')
        ids, parts = arm['ids'], arm['parts']
        answer = lead+ref['expected']+'\n'
        check(len(ids) == len(parts) and all(type(p) is str and p for p in parts)
              and ''.join(parts) == answer and parts[-1] == '\n', 'spelling')
        if tok is not None:
            from .format_run import spell
            check(spell(tok, answer) == (ids, parts), 'encoding changed')
        for token, piece in zip(ids, parts):
            check(type(token) is int and 0 <= token < maximum, 'target ID')
            check(vocab.setdefault(token, piece) == piece, 'inconsistent target ID')
        for mode in MODES:
            trace = arm[mode]
            check(set(trace) == {'choices', 'cache'}, 'unexpected trace')
            choices = trace['choices']
            check(len(choices) == len(ids) and
                  all(type(x) is int and 0 <= x < maximum for x in choices), 'prediction IDs')
            size = ref['size']
            expected = ([size-1] if mode == 'split' else []) + list(range(size, size+len(ids)))
            check(trace['cache'] == expected and all(type(x) is int for x in trace['cache']),
                  'cache length drift')
            for target, guess, old in zip(ids, choices, ref[mode]['token_ids']):
                check(guess == old, 'natural prefix mismatch')
                if target != old:
                    break


def locations(arm, leading):
    """Key by number of code characters before the next prediction."""
    offset = -int(leading)
    out = {}
    for i, part in enumerate(arm['parts']):
        if 1 <= offset <= 11:
            out[offset] = arm['full']['choices'][i] != arm['split']['choices'][i]
        offset += len(part)
    return out


def align(pair, meta):
    maps = {(model, form): locations(pair[model][form], form == 'space')
            for model in NAMES for form in FORMS}
    selected = sorted(set.intersection(*(set(d) for d in maps.values())))
    check(selected, 'no shared interior positions')
    result = dict(seed=meta['seed'], width=meta['width'], position=meta['position'],
                  offsets=selected)
    for m in NAMES:
        result[m] = {f: [p for p in selected if maps[m, f][p]] for f in FORMS}
        a, b = (pair[m][f] for f in FORMS)
        result[m]['isolated_space'] = b['parts'][0] == ' ' and b['ids'][1:] == a['ids']
    return result


def fraction(row, name, form):
    return Fraction(len(row[name][form]), len(row['offsets']))


def describe(rows, name):
    check(rows, 'empty group')
    values = {f: mean(fraction(row, name, f) for row in rows) for f in FORMS}
    changes = [fraction(r, name, 'space')-fraction(r, name, 'bare') for r in rows]
    diff = values['space']-values['bare']
    check(diff == mean(changes), 'unpaired')
    table = Counter()
    for r in rows:
        left, right = (set(r[name][f]) for f in FORMS)
        table['both'] += len(left & right)
        table['bare_only'] += len(left - right)
        table['space_only'] += len(right - left)
        table['neither'] += len(r['offsets']) - len(left | right)
    n = sum(table.values())
    check(n == sum(len(r['offsets']) for r in rows), 'bad denominator')
    return dict(prompts=len(rows), positions=n, cells=dict(table), bare=str(values['bare']),
                space=str(values['space']), change=str(diff),
                fewer=sum(x < 0 for x in changes), more=sum(x > 0 for x in changes),
                same=changes.count(0))


def summary(aligned):
    check(Counter(r['seed'] for r in aligned) == {s: 6 for s in range(2001, 2021)}, 'seed coverage')
    results = {}
    for m in NAMES:
        block = describe(aligned, m)
        changes = [Fraction(describe([r for r in aligned if r['seed'] != s], m)['change'])
                   for s in range(2001, 2021)]
        block['omit_one_seed'] = [str(min(changes)), str(max(changes))]
        for label, flag in [('isolated', True), ('retokenized', False)]:
            selected = [r for r in aligned if r[m]['isolated_space'] == flag]
            block[label] = describe(selected, m) if selected else None
        block['by_offset'] = []
        for offset in range(1, 12):
            subset = [r for r in aligned if offset in r['offsets']]
            block['by_offset'].append(dict(
                offset=offset, eligible=len(subset),
                **{f: sum(offset in r[m][f] for r in subset) for f in FORMS}))
        for f in FORMS:
            check(sum(o[f] for o in block['by_offset']) ==
                  block['cells']['both']+block['cells'][f+'_only'], 'offset total')
        results[m] = block
    results['overlap'] = {f: sum(len(set(r['qwen'][f]) & set(r['smol'][f]))
                                  for r in aligned) for f in FORMS}
    return results


def compute(bundles, tokenizers=None):
    controls, meta = baseline()
    result = {}
    for name in NAMES:
        items = bundles[name]
        check(len(items) == len(controls[name]) == 120, 'incomplete data')
        vocab = {}
        for row, ref in zip(items, controls[name]):
            validate(row, ref, name, vocab, tokenizers[name] if tokenizers else None)
        result[name] = dict(paths=4*len(items), sha256=sha256(encode(items)).hexdigest(),
                            choices=sum(len(r[k]['ids'])*2 for r in items for k in FORMS))
    check(len(meta) == 120 and
          [r['sha'] for r in meta] == [r['sha'] for r in controls['qwen']], 'metadata drift')
    check(all(controls['qwen'][i]['expected'] == controls['smol'][i]['expected']
              for i in range(120)), 'unpaired targets')
    rows = [align({m: bundles[m][i] for m in NAMES}, r) for i, r in enumerate(meta)]
    check(sum(r['paths'] for r in result.values()) == 960, 'path count')
    return dict(files=result, summary=summary(rows),
                exploratory={m: targets(bundles[m], rows, m) for m in NAMES}), rows


def verify(folder=DEST):
    bundles = {}
    for m in NAMES:
        blob = (folder/(m+'.jsonl')).read_text('ascii')
        bundles[m] = [json.loads(line) for line in blob.splitlines()]
        check(encode(bundles[m]) == blob.encode(), 'noncanonical row')
    info, aligned = compute(bundles)
    check(info == read(folder/'summary.json'), 'format summary drift')
    check(aligned == read(folder/'positions.json'), 'alignment drift')
    return info


def export(source, qwen, smol, folder=DEST):
    from tokenizers import Tokenizer
    from .budget import sha
    tokenizers = {}
    rows = {}
    for name, root, control in [('qwen', qwen, QWEN), ('smol', smol, SMOL)]:
        local = source/name
        spec = read(local/'protocol.json')
        conditions = spec.pop('conditions')
        check(spec == read(control/'setup.json'), 'setup mismatch')
        check(len(conditions) == 240 and len(list(local.glob('???.json'))) == 120, 'missing paths')
        check(sha(root/'tokenizer.json') == spec['files']['tokenizer.json'], 'wrong tokenizer')
        tokenizers[name] = Tokenizer.from_file(str(root/'tokenizer.json')).compile()
        rows[name] = [read(local/f'{i:03}.json') for i in range(120)]
        for i, row in enumerate(rows[name]):
            pair = conditions[2*i:2*i+2]
            check(all(p['sha'] == row['sha'] for p in pair), 'wrong protocol order')
            n = row['bare']['full']['cache'][0]
            check([p['first'] for p in pair] == ([n, n-1] if i % 2 == 0 else [n-1, n]),
                  'wrong schedule')
    info, aligned = compute(rows, tokenizers)
    folder.mkdir(exist_ok=True, parents=True)
    for m in NAMES:
        (folder/(m+'.jsonl')).write_bytes(encode(rows[m]))
    for key, data in [('positions', aligned), ('summary', info)]:
        (folder/(key+'.json')).write_bytes((json.dumps(data, indent=2)+'\n').encode('ascii'))
    return verify(folder)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for field in ('source', 'qwen', 'smol'):
        cli.add_argument('--'+field, type=Path)
    args = cli.parse_args()
    if any(vars(args).values()) and not all(vars(args).values()):
        cli.error('export requires --source, --qwen and --smol together')
    info = verify() if not args.source else export(**vars(args))
    for name in NAMES:
        print(name, info['files'][name], info['summary'][name]['change'])
