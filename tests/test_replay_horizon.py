import unittest

from veritas.replay_horizon import matched, counts


def pair(full, split, a, b):
    r = {'full': {'token_ids': full}, 'split': {'token_ids': split}}
    for name, ids in [('full_once', a), ('split_once', b)]:
        r[name] = {'token_ids': ids, 'overrides': [[2, 1]]}
    return r


class HorizonTests(unittest.TestCase):
    def test_immediate_end_and_nondivergence_are_ineligible(self):
        self.assertIsNone(matched({}, 1))
        self.assertIsNone(matched(pair([4, 1], [4, 2, 3], [4, 2, 3], [4, 1]), 1))

    def test_exclude_the_forced_position_and_keep_early_failures(self):
        r = pair([4, 1, 5, 6], [4, 2, 3, 6], [4, 2, 8], [4, 1, 5, 6])
        self.assertEqual(matched(r, 1), (False, True))
        self.assertEqual(matched(r, 2), (False, True))
        self.assertIsNone(matched(r, 3))
        self.assertEqual(counts([{}, r], 2)['split_only'], 1)

    def test_two_successes_count_as_one_pair(self):
        r = pair([4, 1, 5], [4, 2, 3], [4, 2, 3], [4, 1, 5])
        self.assertEqual(counts([r], 1), dict(n=1, both=1, full_only=0, split_only=0, neither=0, rows=[0]))
