"""Compare generated token IDs, including positions after the first mismatch."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from .budget import check, read
from .family_audit import BASE, prefix

REFERENCE = 'ff1065fddd0109bcc5ff023d7d12cd8f61ea55116679512842328d0eb387065a'


def payload(records):
    return json.dumps(sorted(records), separators=(',', ':')).encode('ascii')


def index(records):
    sizes = {row['sha']: row['size'] for row in read(BASE/'pairs.json')}
    table = {}
    for key, first, ids in records:
        check(key in sizes and type(first) is int and first in (sizes[key], sizes[key]-1),
              'unexpected input or schedule')
        check((key, first) not in table, 'duplicate arm')
        check(isinstance(ids, list) and 1 <= len(ids) <= 32 and
              all(type(i) is int and 0 <= i < 49152 for i in ids), 'invalid output IDs')
        check(2 not in ids[:-1], 'early EOS')
        table[key, first] = ids
    check(len(table) == 2*len(sizes) == 240, 'missing outputs')
    return table


def reference():
    records = read(BASE/'ids.json')
    table = index(records)
    check(sha256(payload(records)).hexdigest() == REFERENCE, 'unexpected reference')
    for row in read(BASE/'pairs.json'):
        a, b = [table[row['sha'], row['size']-offset] for offset in (0, 1)]
        check([len(a), len(b)] == [row[k]['predicted'] for k in ('full', 'split')]
              and prefix(a, b) == row['common_prefix'], 'pair mismatch')
    return table


def compare(records):
    original, repeat = reference(), index(records)
    changed = []
    for key, ids in sorted(original.items()):
        other = repeat[key]
        if ids != other:
            changed.append(dict(sha=key[0], first=key[1], step=1+prefix(ids, other)))
    return dict(outputs=len(repeat), generated_ids=sum(map(len, repeat.values())),
                digest=sha256(payload(records)).hexdigest(), differences=changed)


def from_cases(folder):
    paths = sorted(folder.glob('case-*.json'))
    check([p.name for p in paths] == [f'case-{i:03}.json' for i in range(240)], 'case files')
    return [[r['sha'], r['first'], r['token_ids']] for r in map(read, paths)]


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder', type=Path, nargs='?', help='raw veritas.family output directory')
    raw = cli.parse_args().folder
    print(json.dumps(compare(from_cases(raw) if raw else read(BASE/'ids.json')), indent=2))
