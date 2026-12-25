"""Force two canonical answer spellings, logging the unforced ID at each step."""
import argparse
import json
from pathlib import Path

from . import budget, family, holdout, prefill
from .budget import check, read, write_json
from .replay_audit import BASE


def spell(tok, text):
    ids = tok.encode(text, add_special_tokens=False).ids
    parts = [tok.decode([x], skip_special_tokens=False) for x in ids]
    check(''.join(parts) == text and all(parts) and parts[-1] == '\n', 'target tokenization')
    for j in range(1, len(ids)+1):
        check(tok.decode(ids[:j], skip_special_tokens=False) == ''.join(parts[:j]),
              'unstable target prefix')
    return ids, parts


def trace(session, tok, prompt, first, layout, ids, natural):
    raw = prefill.decode_cached(session, tok, prompt, first, *layout, forced_path=ids)
    check(raw['token_ids'] == ids and raw['newline'] and not raw['eos'] and raw['exact'],
          'forced path')
    choices = ids.copy()
    for j, choice in raw['overrides']:
        choices[j-1] = choice
    for given, predicted, old in zip(ids, choices, natural):
        check(predicted == old, 'natural prefix mismatch')
        if given != old:
            break
    return dict(choices=choices, cache=raw['cache_lengths'])


def collect(name, qwen, smol, out):
    import onnxruntime as ort

    if name == 'qwen':
        tok, prompts, design = holdout.prepare(qwen)
        session = budget.initialize(qwen)
        layout = (24, 2, budget.ENDS)
    else:
        tok, prompts, design = family.inputs(qwen, smol)
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 5
        opts.inter_op_num_threads = 1
        session = ort.InferenceSession(str(smol/'model_quantized.onnx'), opts,
                                       providers=['CPUExecutionProvider'])
        layout = (32, 5, (2,))
    check(session.get_providers() == ['CPUExecutionProvider'], 'unexpected provider')
    history = [json.loads(line) for line in (BASE/(name+'.jsonl')).read_text('utf8').splitlines()]
    check(len(history) == len(prompts) == 120, 'prompt coverage')
    folder = out/name
    folder.mkdir(exist_ok=True, parents=True)
    meta = folder/'protocol.json'
    if meta.exists():
        check(read(meta) == design, 'model or design drift')
    else:
        check(not any(folder.iterdir()), 'unexpected files')
        write_json(meta, design)
    for i, old in enumerate(history):
        if (out/'STOP').exists():
            return
        key = old['sha']
        prompt = prompts[key]
        check(old['expected'] == prompt.expected and old['size'] == len(prompt.tokens), 'prompt drift')
        dest = folder/f'{i:03}.json'
        if dest.exists():
            check(read(dest)['sha'] == key, 'wrong checkpoint')
            continue
        row = dict(sha=key)
        forms = [('bare', ''), ('space', ' ')]
        for kind, lead in (forms if i % 4 < 2 else forms[::-1]):
            ids, parts = spell(tok, lead+prompt.expected+'\n')
            arm = dict(ids=ids, parts=parts)
            for c in design['conditions'][2*i:2*i+2]:
                check(c['sha'] == key, 'changed schedule')
                mode = 'full' if c['first'] == old['size'] else 'split'
                arm[mode] = trace(session, tok, prompt, c['first'], layout, ids, old[mode]['token_ids'])
            row[kind] = arm
        write_json(dest, row)
        if (i+1)%10 == 0 or i == 0:
            print(name, i+1, '/ 120', flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for k in ('qwen', 'smol', 'out'):
        cli.add_argument('--'+k, type=Path, required=True)
    args = cli.parse_args()
    for name in ('qwen', 'smol'):
        if not (args.out/'STOP').exists():
            collect(name, **vars(args))
