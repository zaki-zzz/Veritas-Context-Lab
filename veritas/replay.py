"""Cross a single greedy decision between prompt schedules within one export."""
import argparse
from pathlib import Path

from . import budget, family, holdout, prefill
from .budget import check, read, write_json


def run(qwen, smol, name, out, baseline=None):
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
    out.mkdir(parents=True, exist_ok=True)
    config = out/'protocol.json'
    if config.exists():
        check(read(config) == design, 'configuration drift')
    else:
        check(not any(out.iterdir()), 'new directory required')
        write_json(config, design)
    for i in range(120):
        if (out/'STOP').exists():
            return
        path = out/f'pair-{i:03}.json'
        conditions = design['conditions'][2*i:2*i+2]
        key = conditions[0]['sha']
        prompt = prompts[key]
        length = len(prompt.tokens)
        check({c['sha'] for c in conditions} == {key} and
              {c['first'] for c in conditions} == {length, length-1}, 'misaligned pair')
        if path.exists():
            check(read(path)['sha'] == key, 'different checkpoint')
            continue
        pair = dict(sha=key, expected=prompt.expected, size=length)
        for j, meta in enumerate(conditions):
            mode = 'full' if meta['first'] == length else 'split'
            result = prefill.decode_cached(session, tok, prompt, meta['first'], *layout)
            if baseline:
                old = read(baseline/f'case-{2*i+j:03}.json')
                check(old == dict(meta, **result), f'natural output drift at {i}/{mode}')
            pair[mode] = result
        for meta in conditions:
            mode, other = ('full', 'split') if meta['first'] == length else ('split', 'full')
            reference = pair[other]['token_ids']
            if pair[mode]['token_ids'] == reference:
                continue
            for once, suffix in [(True, '_once'), (False, '_path')]:
                result = prefill.decode_cached(session, tok, prompt, meta['first'], *layout,
                                               forced_path=reference, once=once)
                if not once:
                    check(result['token_ids'] == reference, 'path mismatch')
                pair[mode+suffix] = result
        write_json(path, pair)
        if i == 0 or (i+1)%10 == 0:
            print(name, i+1, 'of 120', flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--name', required=True, choices=['qwen', 'smol'])
    for key in ('qwen', 'smol', 'out', 'baseline'):
        cli.add_argument('--'+key, type=Path, required=key in ('qwen', 'out'))
    args = cli.parse_args()
    if args.name == 'smol' and not args.smol:
        cli.error('--smol is required for SmolLM2')
    run(**vars(args))
