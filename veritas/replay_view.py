"""Build the comparison data for direct viewing on disk or over HTTP."""
import json
from pathlib import Path
from .budget import check, read
from .replay_audit import BASE, NAMES, QWEN, SMOL, MODES, audit_pair, verify


def compact_pair(pair, name, control, index):
    examples = []
    for d in audit_pair(name, pair, control):
        mode = d['recipient']
        other = 'split' if mode == 'full' else 'full'
        def seq(arm):
            obj = pair[arm]
            return [obj['token_ids'], obj['decoded'], obj['exact'],
                    'EOS' if obj['eos'] else 'LF' if obj['newline'] else '32']
        examples.append([index, pair['expected'], mode, seq(mode), seq(other),
                         seq(mode+'_once'), pair[mode+'_path']['overrides']])
    return examples


def script():
    verify()
    data = {}
    for name, path in zip(NAMES, (QWEN, SMOL)):
        rows = [json.loads(line) for line in (BASE/(name+'.jsonl')).read_text('utf8').splitlines()]
        controls = read(path/'pairs.json')
        data[name] = [item for i, (row, control) in enumerate(zip(rows, controls))
                      for item in compact_pair(row, name, control, i+1)]
    return render(data)


def render(data):
    return 'const samples='+json.dumps(data, separators=(',', ':')).replace('<',r'\u003c')+'\n'


def check_view():
    check((BASE/'replay.js').read_text('ascii') == script(), 'stale replay data')


if __name__ == '__main__':
    (BASE/'replay.js').write_bytes(script().encode('ascii'))
