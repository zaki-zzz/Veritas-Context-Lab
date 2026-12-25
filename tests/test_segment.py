from copy import deepcopy
from fractions import Fraction
import unittest

from veritas.segment_audit import MODES, NAMES, contrast, measure, summarize


def sample():
    row = dict(seed=3001, width=12, position=0, expected='ABC123456789', source=None,
               offsets=list(range(1, 12)))
    raw = {}
    for m in NAMES:
        text = row['expected']+'\n'
        ids = list(range(1, 14))
        meta = dict(sha='a'*64, size=246)
        raw[m] = dict(sha=meta['sha'])
        for arm, tokens, parts in [
                ('bare', ids, list(text)), ('space', [15]+ids[1:], [' A']+list(text[1:])),
                ('separate', [14]+ids, [' ']+list(text))]:
            meta[arm] = dict(ids=tokens, parts=parts)
            raw[m][arm] = {}
            for mode in MODES:
                cache = ([245] if mode == 'split' else []) + list(range(246, 246+len(tokens)))
                raw[m][arm][mode] = dict(cache=cache, choices=[36]*len(tokens))
        row[m] = meta
    return row, raw


def run_case(row, raw):
    return measure(row, raw, {}, {m: {} for m in NAMES})


class Segment(unittest.TestCase):
    def test_ubuntu_checks_include_identity_only_rows_and_predictions(self):
        from veritas.segment_host import check_records, verify
        from veritas.segment_audit import ROOT, lines, read
        self.assertEqual(verify(), 8048)
        report = read(ROOT/'ubuntu.json')['development']
        rows = lines(ROOT/'development'/'smol.jsonl')
        for field in ('sha', 'choices'):
            bad = deepcopy(rows)
            if field == 'sha':
                next(r for r in bad if len(r) == 1)['sha'] = '0'*64
            else:
                next(r for r in bad if len(r) > 1)['separate']['split']['choices'][2] += 1
            with self.assertRaisesRegex(ValueError, 'digest mismatch'):
                check_records(bad, report)

    def test_same_visible_boundary_different_indices(self):
        row, raw = sample()
        raw['qwen']['space']['split']['choices'][2] = 49
        raw['qwen']['separate']['split']['choices'][3] = 51
        result = run_case(row, raw)
        self.assertEqual(result['qwen']['space'], [2])
        self.assertEqual(result['qwen']['separate'], [2])
        self.assertEqual(result['smol']['space'], [])

    def test_reuse_requires_identical_ids(self):
        row, raw = sample()
        del raw['qwen']['separate']
        with self.assertRaises(ValueError):
            run_case(row, raw)
        row['qwen']['space'] = deepcopy(row['qwen']['separate'])
        row['qwen']['space']['ids'][0] = 14
        del raw['qwen']['space']
        raw['qwen']['space'] = deepcopy(raw['smol']['separate'])
        self.assertFalse(run_case(row, raw)['qwen']['changed'])
        raw['qwen']['separate'] = deepcopy(raw['qwen']['space'])
        with self.assertRaises(ValueError):
            run_case(row, raw)

    def test_corrupt_visible_text_and_targets(self):
        for field, index, value in [('parts', 0, '  A'), ('ids', 1, 99), ('ids', 2, False)]:
            row, raw = sample()
            row['qwen']['space'][field][index] = value
            with self.assertRaises(ValueError):
                run_case(row, raw)

    def test_corrupt_trace(self):
        for field, i, value in [('cache', 0, 246), ('choices', 1, True), ('choices', 2, 49152),
                                ('choices', 0, 38)]:
            row, raw = sample()
            raw['smol']['separate']['split'][field][i] = value
            with self.assertRaises(ValueError):
                run_case(row, raw)

    def test_prompt_weighting_and_seed_omission(self):
        rows = []
        for seed, offsets, b, c in [(1, [1], [1], []), (1, [1, 2], [1], []),
                                   (2, [1, 2, 3], [], [1]), (3, [1], [], [])]:
            r = dict(seed=seed, offsets=offsets)
            for m in NAMES:
                r[m] = dict(changed=seed != 3, bare=[], space=b, separate=c)
            rows.append(r)
        data = summarize(rows, 'qwen')
        item = data['B-C']
        self.assertEqual(Fraction(item['difference']), Fraction(7, 18))
        self.assertEqual(item['omit'], {1: '-1/3', 2: '3/4', 3: '7/18'})
        self.assertEqual(item['cells'], dict(left_only=2, right_only=1, both=0, neither=3))
        self.assertEqual(data['B-A:all']['prompts'], 4)
        self.assertEqual(data['C-A']['prompts'], 3)
        self.assertEqual(contrast(rows, 'qwen', 'space', 'bare')['difference'], '3/8')
