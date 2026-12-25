"""Direct incremental ONNX check of the Ubuntu observation in matched pair 2."""
import argparse
from pathlib import Path
import json
from .family import inputs
from .budget import check, read
from .family_audit import BASE
from .host_tokens import reference
from math import isfinite
from hashlib import sha256

KEY = "b1195efc4bdf74d87c895c808988c102800b1d1bae280a6519ee1d35bd3d73ec"


def run(qwen, smol):
    import numpy as np
    import onnxruntime as ort
    tokenizer, probes, _ = inputs(qwen, smol)
    prompt = probes[KEY]
    check(len(prompt.tokens) == 259 and prompt.expected == "C9EA6459CB94", "different prompt")
    check([tokenizer.decode([i]) for i in (216,198,340,37)] == [" ", "\n", " C", "5"],
          "different tokens")
    options = ort.SessionOptions()
    options.intra_op_num_threads = 5
    options.inter_op_num_threads = 1
    session = ort.InferenceSession(str(smol/'model_quantized.onnx'), options,
                                    providers=['CPUExecutionProvider'])
    keys = [f'{i}.{kind}' for i in range(32) for kind in ('key', 'value')]
    names = ['logits'] + ['present.'+k for k in keys]

    def generate(first, forced, extra=None):
        source = prompt.tokens if extra is None else prompt.tokens + [216]
        chunks = [first]
        if extra is None:
            if first == 258:
                chunks.append(1)
        else:
            chunks += extra
        check(sum(chunks) == len(source), 'chunk sizes')
        boundary = iter(chunks[1:])
        kv = [np.empty((1,5,0,64), dtype=np.float32) for _ in keys]
        emitted = []
        fed = 0
        choices = []
        chunk = source[:first]
        while len(emitted) < (32 if extra is None else 31):
            length = fed+len(chunk)
            batch = {'input_ids': np.array([chunk], np.int64),
                     'attention_mask': np.ones((1,length), np.int64),
                     'position_ids': np.arange(fed,length,dtype=np.int64)[None,:]}
            batch.update({'past_key_values.'+k:v for k,v in zip(keys,kv)})
            logits, *kv = session.run(names, batch)
            check(all(v.shape == (1,5,length,64) for v in kv), 'cache shape')
            fed = length
            if fed < len(source):
                chunk = source[fed:fed+next(boundary)]
                continue
            scores = logits[0,-1]
            check(np.isfinite(scores).all(), 'nonfinite scores')
            if len(emitted) < 2:
                top = np.argsort(-scores, kind='stable')[:3]
                choices.append([[int(i), float(scores[i])] for i in top])
            i = len(emitted)
            selection = forced[i] if i < len(forced) else int(np.argmax(scores))
            emitted.append(selection)
            text = tokenizer.decode(emitted[:-1] if selection == 2 else emitted,
                                    skip_special_tokens=False)
            if selection == 2 or '\n' in text:
                break
            chunk = [selection]
        return dict(chunks=chunks, forced=forced, ids=emitted, text=text,
                    correct=text.partition('\n')[0].strip()==prompt.expected, top3=choices)

    rows = [generate(first, ids) for first, ids in
            [(259, []), (258, []), (258, [216]), (258, [216,37])]]
    expected = [[216,37,33,54,32,54,35,41,8970,39,51,41,198], [198],
                [216,340,41,14555,38,36,37,41,29032,41,36,198]]
    if [r['ids'] for r in rows] != expected + [expected[0]]:
        raise ValueError('different token trajectory from Ubuntu')
    text = tokenizer.decode(prompt.tokens, skip_special_tokens=False)
    check(tokenizer.encode(text+' ', add_special_tokens=False).ids == prompt.tokens+[216],
          'appending a space changed earlier tokenization')
    padded = [generate(first, [], tail) for first, tail in
              [(260, []), (259, [1]), (258, [2]), (258, [1, 1])]]
    for other, row in ((padded[1], rows[0]), (padded[3], rows[2])):
        if other['ids'] != row['ids'][1:] or other['top3'][0] != row['top3'][1]:
            raise ValueError('same decoding schedule disagrees')
    return dict(sha=KEY, expected=prompt.expected, prompt=text, rows=rows, padded=padded)


def verify(data=None):
    """Offline consistency only. Rerun with both tokenizers and the pinned model for logits."""
    if data is None:
        data = read(BASE.parent/'replay'/'space.json')
    pair = read(BASE/'pairs.json')[1]
    check(data['sha'] == KEY == pair['sha'] and
          sha256(data['prompt'].encode('ascii')).hexdigest() == pair['text_sha'], 'wrong prompt')
    target = data['expected']
    question = data['prompt'].splitlines()[-2].split()[-1].rstrip('?')
    check(f'Archive {question} | access code {target}\n' in data['prompt'] and
          target == 'C9EA6459CB94' and question == '51F0F39CA7C9', 'wrong field')
    controls = reference()
    full, split, one, two = data['rows']
    padded = data['padded']
    check(full['ids'] == controls[KEY,259] and split['ids'] == controls[KEY,258], 'control')
    arms = data['rows']+padded
    check([a['chunks'] for a in arms] ==
          [[259],[258,1],[258,1],[258,1],[260],[259,1],[258,2],[258,1,1]], 'schedule')
    check([a['forced'] for a in arms] == [[],[],[216],[216,37],[],[],[],[]], 'forced IDs')
    check([a['text'] for a in arms] ==
          [' '+question+'\n', '\n', '  '+target+'\n', ' '+question+'\n'] +
          [question+'\n']*2 + [' '+target+'\n']*2, 'whitespace or output changed')
    check(one['ids'] == [216,340,41,14555,38,36,37,41,29032,41,36,198] and
          two['ids'] == full['ids'], 'different trajectory')
    for p, expected in zip(padded, [full,full,one,one]):
        check(p['ids'] == expected['ids'][1:], 'padded output changed')
    check(split['top3'][0] == one['top3'][0] == two['top3'][0] and
          one['top3'][1] == two['top3'][1] and
          padded[1]['top3'][0] == full['top3'][1] and
          padded[3]['top3'][0] == one['top3'][1], 'different scores at same state')
    for a in arms:
        check(a['correct'] is (a['text'].split('\n')[0].strip() == target), 'incorrect score')
        check(len(a['top3']) == min(2, len(a['ids'])), 'missing scores')
        for i, scores in enumerate(a['top3']):
            check(len(scores) == len({k for k, _ in scores}) == 3 and
                  all(type(k) is int and 0 <= k < 49152 and isfinite(s) for k,s in scores)
                  and scores[0][1] > scores[1][1] >= scores[2][1], 'invalid ranking')
            check(a['ids'][i] == (a['forced'][i] if i < len(a['forced']) else scores[0][0]),
                  'unexpected choice')
    return [a['correct'] for a in arms]


if __name__ == '__main__':
    cli=argparse.ArgumentParser()
    for key in ('qwen','smol'):
        cli.add_argument('--'+key, type=Path, required=True)
    result = run(**vars(cli.parse_args()))
    verify(result)
    print(json.dumps(result, indent=2))
