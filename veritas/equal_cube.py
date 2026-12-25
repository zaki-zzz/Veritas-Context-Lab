"""All 512 source combinations for one exploratory case, with two reading schedules."""
import argparse
from pathlib import Path

from .budget import check, read, write_json
from .equal_patch import prefill_pair, step
from .equal_run import ARMS, MODES, prepare, session_for


def cube(session,layout,item,mode):
    pair,_ = prefill_pair(session,layout,item,mode)
    n,heads = len(item['tokens']),layout[1]
    for j in range(8):
        check(item['L'][j+2]==item['R'][j+2], 'wrong common digit')
        for arm in ARMS:
            pair[arm],_ = step(session,pair[arm],[item[arm][j+2]],heads)
    check(item['L'][10]==item['R'][10], 'ninth digit')
    # Rebuild the mixed past from the two unmodified runs. The current
    # input is digit 9. No child of a synthetic cache is used as a source.
    answers = []
    for mask in range(512):
        # bit 0 selects the letter pair, bits 1..8 select older digit slots
        cache = {k:t.copy() for k,t in pair['L'].items()}
        for b in range(9):
            if (mask>>b)&1:
                section = slice(n,n+2) if b==0 else slice(n+b+1,n+b+2)
                for k,t in cache.items():
                    t[:,:,section,:] = pair['R'][k][:,:,section,:]
        _,choice = step(session,cache,[item['L'][10]],heads)
        answers.append(choice)
        if len(answers)%64==0:
            print(mode,len(answers),flush=True)
    return answers


def collect(qwen,smol,out):
    toks,plan = prepare(qwen,smol,only='qwen')
    check(plan[0]['expected']=='AA3278879876' and plan[0]['position']==0, 'case')
    item = plan[0]['qwen']
    session,layout = session_for('qwen',qwen)
    out.mkdir(exist_ok=True,parents=True)
    for mode in MODES:
        dest = out/(mode+'.json')
        if dest.exists():
            check(read(dest)['sha']==item['sha'], 'checkpoint')
            continue
        answers = cube(session,layout,item,mode)
        vocab = {str(i):toks['qwen'].decode([i],skip_special_tokens=False) for i in set(answers)}
        write_json(dest,dict(sha=item['sha'],choices=answers,decoded=vocab))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('qwen','smol','out'):
        parser.add_argument('--'+key,type=Path,required=True)
    collect(**vars(parser.parse_args()))
