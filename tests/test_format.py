from copy import deepcopy
from fractions import Fraction
import unittest

from veritas.format_audit import align, describe, summary, validate


def reference():
    return dict(sha='test', expected='ABC123456789', size=246,
                full=dict(token_ids=[11, 12, 90]), split=dict(token_ids=[11, 12, 90]))


def example():
    result = dict(sha='test')
    for name, first in [('bare', []), ('space', [' '])]:
        parts = first+list(reference()['expected']+'\n')
        ids = [10] * len(first) + list(range(11, 24))
        cache = list(range(246, 246+len(ids)))
        guesses = [11, 12, 90]+ids[3:]
        result[name] = dict(parts=parts, ids=ids,
                            full=dict(choices=guesses.copy(), cache=cache),
                            split=dict(choices=guesses.copy(), cache=[245]+cache))
    return result


class Format(unittest.TestCase):
    def test_checks_until_first_forced_difference(self):
        data = example()
        data['space']['split']['choices'][1] = 100
        validate(data, reference(), 'smol', {})
        for change in (
                lambda r: r.update(sha='other'),
                lambda r: r['space']['parts'].pop(),
                lambda r: r['space']['ids'].__setitem__(1, 10),
                lambda r: r['bare']['full']['choices'].__setitem__(2, 13),
                lambda r: r['space']['full']['choices'].__setitem__(0, 12),
                lambda r: r['bare']['split']['cache'].pop(0),
                lambda r: r['bare']['split']['choices'].__setitem__(-1, 49152),
                lambda r: r['space']['split']['choices'].pop()):
            bad = deepcopy(data)
            change(bad)
            with self.assertRaises(ValueError):
                validate(bad, reference(), 'smol', {})

    def test_match_by_characters_across_all_forms(self):
        a, b = example(), example()
        b['space']['parts'][:3] = [' AB']
        b['space']['ids'][:3] = [100]
        a['bare']['full']['choices'][1:3] = [33, 34]
        a['space']['full']['choices'][3] = 34
        a['space']['full']['choices'][-1] = 44  # LF is outside the interior
        got = align(dict(qwen=a, smol=b), dict(seed=2001, width=1, position='early'))
        self.assertEqual(got['offsets'], list(range(2, 12)))
        self.assertEqual(got['qwen'], dict(bare=[2], space=[2], isolated_space=True))
        self.assertFalse(got['smol']['isolated_space'])
        b['space']['parts'] = [' ABC123456789', '\n']
        with self.assertRaises(ValueError):
            align(dict(qwen=a, smol=b), dict(seed=2001, width=1, position='early'))

    def test_prompt_mean_and_paired_cells(self):
        a = dict(offsets=[2], qwen=dict(bare=[2], space=[]))
        b = dict(offsets=[1, 2, 3, 4], qwen=dict(bare=[1], space=[1, 2]))
        info = describe([a, b], 'qwen')
        self.assertEqual(info['change'], '-3/8')
        self.assertEqual(info['cells'], dict(both=1, space_only=1, bare_only=1, neither=2))
        self.assertEqual((info['more'], info['fewer'], info['same']), (1, 1, 0))

    def test_agreement_is_not_accuracy(self):
        from veritas.format_targets import classify, report
        for choices, kind in [((1, 1, 1), 'correct'), ((1, 2, 2), 'same_wrong'),
                              ((1, 1, 3), 'one_correct'), ((1, 2, 3), 'different_wrong')]:
            self.assertEqual(classify(choices), kind)
        a = example()
        rows = [align(dict(qwen=a, smol=a), dict(seed=2001, width=1, position=0))]
        result = report([a], rows, 'qwen')
        self.assertEqual(result['equal_prescribed_ids'], 11)
        self.assertEqual(result['pooled']['bare'], dict(correct=10, same_wrong=1))
        a['bare']['split']['choices'][1] += 1
        with self.assertRaises(ValueError):
            report([a], rows, 'qwen')

    def test_omit_an_entire_seed(self):
        rows = []
        for s in range(2001, 2021):
            arm = dict(bare=[], space=[1] if s == 2001 else [], isolated_space=True)
            rows.extend([dict(seed=s, offsets=[1], smol=arm, qwen=arm)]*6)
        got = summary(rows)
        self.assertEqual(got['overlap']['space'], 6)
        self.assertEqual(Fraction(got['qwen']['change']), Fraction(1, 20))
        self.assertEqual(got['qwen']['omit_one_seed'], ['0', '1/19'])
        self.assertIsNone(got['smol']['retokenized'])
        with self.assertRaises(ValueError):
            summary(rows[:-1])
