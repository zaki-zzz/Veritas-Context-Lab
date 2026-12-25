"""Compute a whole-file digest and consecutive groups of twelve SmolLM2 rows."""
from hashlib import sha256
import json
from pathlib import Path
import argparse

from .budget import check, read
from .format_audit import BASE, DEST, FORMS, encode, validate


def digest(rows):
    return sha256(encode(rows)).hexdigest()


def fingerprint(folder=None):
    if folder is None:
        rows = [json.loads(line) for line in (DEST/'smol.jsonl').read_bytes().splitlines()]
    else:
        rows = [read(folder/f'{i:03}.json') for i in range(120)]
    history = [json.loads(line) for line in (BASE/'smol.jsonl').read_bytes().splitlines()]
    check(len(rows) == len(history) == 120, 'need 120 records')
    vocab = {}
    for r, ref in zip(rows, history):
        validate(r, ref, 'smol', vocab)
    return dict(rows=len(rows), choices=sum(2*len(r[f]['ids']) for r in rows for f in FORMS),
                all_rows=digest(rows),
                consecutive_12=[digest(rows[i:i+12]) for i in range(0, 120, 12)],
                choices_per_group=[sum(2*len(r[f]['ids']) for r in rows[i:i+12] for f in FORMS)
                                   for i in range(0, 120, 12)])


def verify():
    result = fingerprint()
    check(result == read(DEST/'ubuntu.json'), 'host comparison differs')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, help='folder of numbered SmolLM2 checkpoints')
    args = parser.parse_args()
    info = fingerprint(args.raw)
    print(json.dumps(info, indent=2))
    if not args.raw:
        verify()
    if args.raw:
        check(info == verify(), 'different records')
