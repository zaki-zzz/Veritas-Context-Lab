import unittest

from veritas.space_case import BASE, read, verify


class SpaceCase(unittest.TestCase):
    def test_outcomes(self):
        self.assertEqual(verify(), [False, False, True, False, False, False, True, True])

    def test_reject_alterations(self):
        for mutate in (lambda d: d['rows'][2].update(text=' C9EA6459CB94\n'),
                       lambda d: d['rows'][2]['forced'].append(340),
                       lambda d: d['padded'][3].update(chunks=[258, 2]),
                       lambda d: d['padded'][3]['top3'][0][0].__setitem__(1, 15.0),
                       lambda d: d['rows'][1].update(correct=True),
                       lambda d: d.update(prompt=d['prompt']+' ')):
            d = read(BASE.parent/'replay'/'space.json')
            mutate(d)
            with self.assertRaises(ValueError):
                verify(d)
