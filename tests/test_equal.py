from copy import deepcopy
import unittest

from veritas.equal_audit import (ARMS, CASES, MODES, ROOT, audit, lines, observation,
                                 patch_check, summarize, verify_item)
from veritas.equal_edges import analyze
from veritas.budget import read


def synthetic():
    m = {'sha':'abc'}
    for arm in ARMS:
        m[arm] = {mode:{'choices':[9,9]+[1]*10+[3]} for mode in MODES}
    return m


class EqualTests(unittest.TestCase):
    def test_eligibility_and_seed_pairs(self):
        self.assertEqual(len(CASES),68)
        self.assertEqual(CASES[0],(4101,'AA3278879876',0))
        self.assertEqual(CASES[-1][0],4136)
        self.assertTrue(all(x[1][:2] not in ('EB','FB') for x in CASES))
        self.assertEqual(len({x[1] for x in CASES}),34)

    def test_missing_id_effect_in_agreement_statistic(self):
        a = synthetic()
        for mode in MODES:
            a['R'][mode]['choices'][3] = 4
        a['L']['full']['choices'][11] = 2
        # Shift right by one beyond the final digit. Must not enter either count.
        a['L']['split']['choices'][12] = 0
        rows = [observation(i,seed,j,a if i==0 else synthetic())
                for i,seed in enumerate([42,42,43,43]) for j in range(1,10)]
        r = summarize(rows)
        self.assertEqual((r['changes'],r['L_only'],r['signed']),(1,1,'1/36'))
        self.assertEqual(r['omit'],{'42':'0','43':'1/18'})
        self.assertEqual(r['affected_prompts'],[1])
        self.assertEqual(r['ID_changes'],dict(full=2,split=1,either=2,stable_agreement=1))

    def test_canceling_switches(self):
        a = synthetic()
        a['R']['split']['choices'][3] = 2
        a['L']['full']['choices'][4] = 2
        a['L']['full']['choices'][5] = 2
        a['R']['full']['choices'][5] = 2
        r = summarize([observation(i,i,j,a) for i in (1,2) for j in (1,2,3)])
        self.assertEqual((r['changes'],r['both'],r['signed']),(4,2,'0'))
        self.assertEqual(r['change_rate'],'2/3')

    def test_published_data(self):
        s = audit()
        for m in ('qwen','smol'):
            self.assertEqual(s[m]['later']['positions'],612)
            self.assertEqual(s[m]['first']['positions'],68)
            self.assertEqual(s[m]['choices'],3536)

    def test_shared_wrong_predictions(self):
        plan = lines(ROOT/'inputs.jsonl')
        wrong = []
        for i,r in enumerate(lines(ROOT/'smol.jsonl')):
            for j in range(10):
                choices = {r[a][mode]['choices'][j+2] for a in ARMS for mode in MODES}
                self.assertEqual(len(choices),1)
                if choices!={plan[i]['smol']['L'][j+2]}:
                    wrong.append((i+1,j))
        self.assertEqual(wrong,[(4,1),(18,9)])

    def test_reject_misalignment(self):
        p = lines(ROOT/'inputs.jsonl')[0]
        r = lines(ROOT/'qwen.jsonl')[0]
        def apply(f):
            model,result = deepcopy(p['qwen']),deepcopy(r)
            f(model,result)
            with self.assertRaises(ValueError):
                verify_item(model,result,'qwen',p['expected'],{})
        apply(lambda m,r: m['tokens'].pop())
        apply(lambda m,r: m['R'].__setitem__(2,500))
        apply(lambda m,r: r['R']['full']['choices'].__setitem__(0,61))
        apply(lambda m,r: r['L']['split']['cache'].pop(0))
        apply(lambda m,r: r['L']['full']['choices'].__setitem__(10,True))

    def test_reject_corrupt_controls(self):
        r = lines(ROOT/'qwen.jsonl')[0]
        patch = lines(ROOT/'qwen-patch.jsonl')[0]
        for i,cell in [(0,'LR'),(4,'RR')]:
            p = deepcopy(patch)
            p['full']['predictions'][i][cell] += 1
            with self.assertRaises(ValueError):
                patch_check(r,p,'qwen')
        raw = read(ROOT/'cube.json')
        for i in (0,1,510,511):
            copy = deepcopy(raw)
            copy['split']['choices'][i] = 219
            with self.assertRaises(ValueError):
                analyze(copy,patch)

    def test_edge_orientation(self):
        raw = {m:dict(sha='example',choices=[21]*512,decoded={'21':'6'}) for m in MODES}
        raw['split']['choices'] = [198 if i&32 else 21 for i in range(512)]
        raw['split']['decoded']['198'] = '\n'
        matrix = {m:{'predictions':[None]*8+[dict(zip(('LL','LR','RL','RR'),
                  (v['choices'][j] for j in (0,510,1,511))))]} for m,v in raw.items()}
        r = analyze(raw,dict(sha='example',**matrix))
        self.assertEqual([e['changed'] for e in r['edges']],[0]*5+[256]+[0]*3)
        self.assertEqual(r['edges'][5]['lost'],0)
