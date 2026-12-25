"""Equal-length boundary shift. See results/replay/MATCHED-PLAN.md."""
import argparse
from hashlib import sha256
from itertools import product
from pathlib import Path

from .budget import check, read, sha, write_json
from .format_run import trace
from .probes import Builder, code, digest, Prompt
from .segment_run import NAMES, MODES, QWEN, SMOL, session_for

ARMS = ('L', 'R')


def targets():
    for i, (x,y) in enumerate(product('ABCDEF', repeat=2)):
        seed = 4101+i
        digits = f'{int(digest([seed,1,"digits"]),16) % 10**10:010d}'
        yield seed, x+y+digits


def pieces(answer, arm):
    x,y,*digits = answer
    head = [' '+x, y] if arm == 'L' else [' ', x+y]
    return head + digits + ['\n']


def encode_arm(tok, answer, arm):
    ids = []
    for part in pieces(answer, arm):
        seq = tok.encode(part, add_special_tokens=False).ids
        if len(seq) != 1:
            return None
        check(tok.decode(seq, skip_special_tokens=False) == part, 'token text')
        ids.extend(seq)
    check(tok.decode(ids, skip_special_tokens=False) == ' '+answer+'\n', 'spelling')
    return ids


def inputs(tok, seed, answer):
    def encode(text, special=False):
        return tok.encode(text, add_special_tokens=special).ids
    b = Builder(encode, seed, 1)
    b.extend(246)
    label = code(seed, 1, 'target')
    needle = encode(f'\nArchive {label} | access code {answer}\n')
    available = 246-len(b.header)-len(needle)-len(b.question)
    check(available >= 100, 'padding')
    for pos,start in [(0,0),(50,(available+1)//2)]:
        tokens = b.header+b.padding[:start]+needle+b.padding[start:available]+b.question
        text = tok.decode(tokens, skip_special_tokens=False)
        check(len(tokens)==246 and text.count(answer)==1 and text.count(label)==2,
              'ambiguous target')
        yield pos,tokens,text


def prepare(qwen, smol, only=None):
    import numpy
    import onnxruntime
    import tokenizers
    toks = {}
    for name,root,spec in [('qwen',qwen,QWEN),('smol',smol,SMOL)]:
        meta = read(spec/'setup.json')
        check((meta['ort'], meta['tokenizers'], meta['numpy']) ==
              (onnxruntime.__version__, tokenizers.__version__, numpy.__version__), 'versions')
        for file, checksum in meta['files'].items():
            if only and only != name and file != 'tokenizer.json':
                continue
            check(sha(root/file)==checksum, 'file drift '+file)
        toks[name] = tokenizers.Tokenizer.from_file(str(root/'tokenizer.json')).compile()
    plan,excluded = [],[]
    for seed,answer in targets():
        arms = {m:{a:encode_arm(tok,answer,a) for a in ARMS} for m,tok in toks.items()}
        if any(seq is None for arm in arms.values() for seq in arm.values()):
            excluded.append(answer[:2])
            continue
        for pos,qids,text in inputs(toks['qwen'],seed,answer):
            row = dict(seed=seed, expected=answer, position=pos,
                       text_sha=sha256(text.encode()).hexdigest())
            for m,tok in toks.items():
                ids = qids if m=='qwen' else tok.encode(text,add_special_tokens=False).ids
                check(tok.decode(ids,skip_special_tokens=False)==text, 'different prompt')
                row[m] = dict(tokens=ids, sha=digest(ids), **arms[m])
            plan.append(row)
    check(excluded==['EB','FB'] and len(plan)==68, 'vocabulary exclusion drift')
    return toks,plan


def collect(qwen, smol, out, plan_only=False, only=None):
    toks,plan = prepare(qwen,smol,only)
    out.mkdir(parents=True,exist_ok=True)
    path = out/'inputs.json'
    if path.exists():
        check(read(path)==plan,'changed plan')
    else:
        check(not any(out.iterdir()),'nonempty output')
        write_json(path,plan)
    print('Verified', len(plan), 'inputs', flush=True)
    if plan_only:
        return
    for m,root in [('qwen',qwen),('smol',smol)]:
        if only and only != m:
            continue
        folder = out/m
        folder.mkdir(exist_ok=True)
        session = None
        for i,row in enumerate(plan):
            if (out/'STOP').exists():
                return
            item = row[m]
            dest = folder/f'{i:03}.json'
            if dest.exists():
                saved = read(dest)
                check(saved['sha']==item['sha'] and set(saved)=={'sha',*ARMS},'checkpoint')
                continue
            if session is None:
                session,layout = session_for(m,root)
            p = Prompt(item['tokens'],row['expected'],None,None,item['sha'])
            result = dict(sha=p.digest)
            for arm in (ARMS if i%4<2 else ARMS[::-1]):
                result[arm] = {}
                for mode in (MODES if i%2==0 else MODES[::-1]):
                    first = len(p.tokens)-int(mode=='split')
                    result[arm][mode] = trace(session,toks[m],p,first,layout,item[arm],[])
            write_json(dest,result)
            if i%4==0 or i==len(plan)-1:
                print(m,i+1,flush=True)
        del session


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('qwen','smol','out'):
        parser.add_argument('--'+key, type=Path,required=True)
    parser.add_argument('--only',choices=NAMES)
    parser.add_argument('--plan-only',action='store_true')
    collect(**vars(parser.parse_args()))
