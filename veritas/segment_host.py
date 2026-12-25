"""Compare published or raw SmolLM2 rows to the reported Ubuntu measurements."""
import argparse
from hashlib import sha256
from pathlib import Path

from .budget import check, read
from .format_audit import SMOL, encode
from .segment_audit import COHORTS, ROOT, lines


def check_records(records, report):
    check(len(records) == report['rows'] == 120, 'Ubuntu row coverage')
    check(sum(set(row) == {'sha'} for row in records) == report['sha_only'], 'reused rows')
    check(sha256(encode(records)).hexdigest() == report['raw_sha'], 'Ubuntu digest mismatch')
    traces = [trace for row in records for arm, data in row.items() if arm != 'sha'
              for trace in data.values()]
    check(len(traces) == report['paths'], 'Ubuntu path count')
    choices = sum(len(t['choices']) for t in traces)
    check(choices == report['choices'], 'Ubuntu choice count')
    return choices


def verify(raw=None):
    host = read(ROOT/'ubuntu.json')
    meta = read(SMOL/'setup.json')
    check(host['export'] == 'smol' and all(host[k] == meta[k] for k in ('ort', 'tokenizers', 'numpy')),
          'Ubuntu environment')
    total = 0
    for cohort, start in COHORTS.items():
        rows = (lines(ROOT/cohort/'smol.jsonl') if raw is None else
                [read(raw/f'{i:03}.json') for i in range(start, start+120)])
        total += check_records(rows, host[cohort])
    return total


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--raw', type=Path)
    print('SmolLM2 choices covered by matching Ubuntu digests', verify(cli.parse_args().raw))
