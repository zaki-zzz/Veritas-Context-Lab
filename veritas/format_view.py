"""Compact display data with a reversible link to each measured token."""
import json

from .budget import check, read
from .format_audit import DEST, FORMS, NAMES, verify


def display(row, part, leading):
    offset = -int(leading)
    out = {}
    for i, piece in enumerate(part['parts']):
        if offset in row['offsets']:
            out[offset] = [piece, part['ids'][i], part['full']['choices'][i],
                           part['split']['choices'][i]]
        offset += len(piece)
    check(list(out) == row['offsets'], 'missing display data')
    return out


def script():
    stats = verify()['summary']
    rows = read(DEST/'positions.json')
    for m in NAMES:
        raw = (DEST/(m+'.jsonl')).read_text('ascii').splitlines()
        for line, entry in zip(raw, rows):
            obj = json.loads(line)
            entry['code'] = ''.join(obj['bare']['parts'][:-1])
            for f in FORMS:
                view = display(entry, obj[f], f == 'space')
                check([i for i, a in view.items() if a[2] != a[3]] == entry[m][f],
                      'wrong displayed divergence')
                entry[m][f] = view
            entry[m]['parts'] = [obj[f]['parts'][:-1] for f in FORMS]
    data = json.dumps(dict(rows=rows, stats=stats), separators=(',', ':')).replace('<', r'\u003c')
    return 'const measured='+data+'\n'


def check_view():
    check((DEST/'measured.js').read_text('ascii') == script(), 'stale format display')


if __name__ == '__main__':
    (DEST/'measured.js').write_bytes(script().encode('ascii'))
