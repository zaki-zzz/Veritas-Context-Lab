"""Matched visible text, alternative token sequences. See SEGMENT-PLAN.md."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import random

from . import budget, format_audit, width
from .budget import check, read, write_json
from .format_audit import DEST, MODES, NAMES, QWEN, SMOL
from .format_run import spell, trace
from .probes import Prompt, digest

ARMS = ('bare', 'space', 'separate')
ORDER = 263001
SEEDS = range(3001, 3021)


def spaced(tok, expected):
    ids, parts = spell(tok, expected+'\n')
    lead = tok.encode(' ', add_special_tokens=False).ids
    check(len(lead) == 1, 'single space ID')
    arms = [(ids, parts), spell(tok, ' '+expected+'\n'), (lead+ids, [' ']+parts)]
    for seq, pieces in arms:
        for j in range(1, len(seq)+1):
            check(tok.decode(seq[:j], skip_special_tokens=False) == ''.join(pieces[:j]),
                  'prefix text')
    return {key: dict(ids=a, parts=b) for key, (a, b) in zip(ARMS, arms)}


def boundaries(arm, lead):
    j = -int(lead)
    points = {}
    for i, piece in enumerate(arm['parts']):
        if 1 <= j <= 11:
            points[j] = i
        j += len(piece)
    return points


def match(arms):
    maps = {(m, a): boundaries(arms[m][a], a != 'bare') for m in NAMES for a in ARMS}
    offsets = sorted(set.intersection(*(set(d) for d in maps.values())))
    check(offsets, 'no shared prefix')
    for m in NAMES:
        for j in offsets:
            check(len({arms[m][a]['ids'][maps[m, a][j]] for a in ARMS}) == 1,
                  'changed next target')
    return offsets, maps


def prepare(qwen, smol, only=None):
    import numpy
    import onnxruntime
    import tokenizers
    from tokenizers import Tokenizer
    format_audit.verify()
    qtok, history = budget.rebuild(qwen)
    for m, path, spec in [('qwen', qwen, QWEN), ('smol', smol, SMOL)]:
        meta = read(spec/'setup.json')
        check((meta['ort'], meta['tokenizers'], meta['numpy']) ==
              (onnxruntime.__version__, tokenizers.__version__, numpy.__version__), 'versions')
        for file, value in meta['files'].items():
            if only and only != m and file != 'tokenizer.json':
                continue
            check(budget.sha(path/file) == value, 'changed '+m+' '+file)
    toks = dict(qwen=qtok, smol=Tokenizer.from_file(str(smol/'tokenizer.json')).compile())

    def encode(text, special):
        return qtok.encode(text, add_special_tokens=special).ids

    def decode(p):
        return qtok.decode(p.tokens, skip_special_tokens=False)

    earlier = {decode(p) for p in history.values()}
    answers = {p.expected for p in history.values()}
    old = [json.loads(line) for line in (DEST/'qwen.jsonl').read_text('utf8').splitlines()]
    controls = {r['sha']: i for i, r in enumerate(old)}
    prompts = []
    for seed in [*range(2001, 2021), *SEEDS]:
        for (pos, w), (idx, p, _) in width.prompts(encode, seed):
            text = decode(p)
            check(text.isascii() and text.count(p.expected) == 1, 'ambiguous prompt')
            dev = seed not in SEEDS
            if dev:
                earlier.add(text)
                answers.add(p.expected)
            else:
                check(text not in earlier and p.expected not in answers, 'not fresh')
            ids = toks['smol'].encode(text, add_special_tokens=False).ids
            check(toks['smol'].decode(ids, skip_special_tokens=False) == text, 'text drift')
            pair = dict(qwen=p, smol=Prompt(ids, p.expected, None, None, digest(ids)))
            arms = {m: spaced(tok, p.expected) for m, tok in toks.items()}
            offsets, _ = match(arms)
            row = dict(seed=seed, position=pos, width=w, index=idx, expected=p.expected,
                       source=controls[p.digest] if dev else None,
                       text_sha=sha256(text.encode()).hexdigest(), offsets=offsets)
            for m in NAMES:
                row[m] = dict(sha=pair[m].digest, size=len(pair[m].tokens), **arms[m])
            prompts.append((row, pair))
    check(len({r['text_sha'] for r, _ in prompts}) == len(prompts) == 240, 'duplicate text')
    check(len({r['expected'] for r, _ in prompts}) == 120, 'duplicate answer')
    random.Random(ORDER).shuffle(prompts)
    prompts.sort(key=lambda x: x[0]['source'] is None)
    return toks, prompts


def unique(row, name):
    model = row[name]
    arms = [] if row['source'] is not None else ['bare', 'space']
    if model['space']['ids'] != model['separate']['ids']:
        arms.append('separate')
    return arms


def session_for(name, path):
    if name == 'qwen':
        return budget.initialize(path), (24, 2, budget.ENDS)
    import onnxruntime as ort
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 5
    opts.inter_op_num_threads = 1
    session = ort.InferenceSession(str(path/'model_quantized.onnx'), opts,
                                   providers=['CPUExecutionProvider'])
    check(session.get_providers() == ['CPUExecutionProvider'], 'unexpected provider')
    return session, (32, 5, (2,))


def collect(qwen, smol, out, plan_only=False, only=None):
    toks, prompts = prepare(qwen, smol, only)
    out.mkdir(parents=True, exist_ok=True)
    plan = [r for r, _ in prompts]
    fp = out/'inputs.json'
    if fp.exists():
        check(read(fp) == plan, 'changed plan')
    else:
        check(not any(out.iterdir()), 'new directory required')
        write_json(fp, plan)
    for start in (0, 120):
        rows = plan[start:start+120]
        print(start, len(rows), 'digits', sum(r['expected'][0].isdigit() for r in rows),
              'positions', sum(len(r['offsets']) for r in rows),
              'new paths', [2*sum(len(unique(r, m)) for r in rows) for m in NAMES], flush=True)
    if plan_only:
        return
    for start in (0, 120):
        for name, root in [('qwen', qwen), ('smol', smol)]:
            if only and only != name:
                continue
            session = None
            folder = out/name
            folder.mkdir(exist_ok=True)
            for i in range(start, start+120):
                if (out/'STOP').exists():
                    return
                row, pair = prompts[i]
                p = pair[name]
                dest = folder/f'{i:03}.json'
                order = unique(row, name)
                record = dict(sha=p.digest)
                if dest.exists():
                    saved = read(dest)
                    check(saved['sha'] == p.digest and set(saved) == {'sha', *order}, 'checkpoint')
                    continue
                if order and session is None:
                    session, layout = session_for(name, root)
                for a in (order if i % 4 < 2 else order[::-1]):
                    arm = row[name][a]
                    record[a] = {}
                    for mode in (MODES if i % 2 == 0 else MODES[::-1]):
                        first = len(p.tokens)-int(mode == 'split')
                        record[a][mode] = trace(session, toks[name], p, first, layout, arm['ids'], [])
                write_json(dest, record)
                if (i+1)%10 == 0:
                    print(name, i+1, flush=True)
            del session


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('qwen', 'smol', 'out'):
        parser.add_argument('--'+arg, type=Path, required=True)
    parser.add_argument('--only', choices=NAMES)
    parser.add_argument('--plan-only', action='store_true')
    collect(**vars(parser.parse_args()))
