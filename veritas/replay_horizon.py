"""Score free predictions after a swap on matched, fixed-length windows."""
import json

from .replay_audit import BASE, NAMES, check, verify as verify_replays


def matched(row, k):
    """Return (full recipient, split recipient), or None for insufficient follow-up."""
    if 'full_once' not in row:
        return None
    t = row['full_once']['overrides'][0][0]  # one-based forced choice
    check(t == row['split_once']['overrides'][0][0], 'different swap steps')
    if any(len(row[m]['token_ids']) < t+k for m in ('full', 'split')):
        return None
    # Eligibility uses the natural references alone. An early stop in a
    # recipient is a disagreement, never a reason to drop the pair.
    return tuple(row[m+'_once']['token_ids'][t:t+k] == row[other]['token_ids'][t:t+k]
                 for m, other in [('full', 'split'), ('split', 'full')])


def counts(rows, k):
    table = dict(both=0, full_only=0, split_only=0, neither=0)
    eligible = []
    for i, row in enumerate(rows):
        pair = matched(row, k)
        if pair is None:
            continue
        eligible.append(i)
        full, split = pair
        key = ('both' if split else 'full_only') if full else ('split_only' if split else 'neither')
        table[key] += 1
    return dict(n=len(eligible), **table, rows=eligible)


def compute():
    from .family_audit import verify as verify_pairing
    verify_pairing()
    verify_replays()
    data = {}
    for name in NAMES:
        lines = (BASE/(name+'.jsonl')).read_text('utf8').splitlines()
        data[name] = [json.loads(line) for line in lines]
    out = {}
    for k in (1, 2, 4, 8):
        groups = {name: counts(rows, k) for name, rows in data.items()}
        shared = sorted(set(groups['qwen']['rows']) & set(groups['smol']['rows']))
        groups['shared_rows'] = shared
        for name, rows in data.items():
            groups[name]['shared_both'] = sum(all(matched(rows[i], k)) for i in shared)
        out[str(k)] = groups
    for name in NAMES:
        cohort = out['8'][name]['rows']
        for k, groups in out.items():
            groups[name]['both_in_eight_step_cohort'] = sum(
                all(matched(data[name][i], int(k))) for i in cohort)
    return out


def verify():
    expected = compute()
    check(json.loads((BASE/'horizon.json').read_text('utf8')) == expected, 'window table drift')
    return [expected['1'][name]['n'] for name in NAMES]


if __name__ == '__main__':
    print(json.dumps(compute(), indent=2))
