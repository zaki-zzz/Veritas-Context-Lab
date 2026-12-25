import unittest
from veritas.host_tokens import BASE, compare, read, REFERENCE


class HostTokens(unittest.TestCase):
    def setUp(self):
        self.rows = read(BASE/'ids.json')

    def test_sorted_digest(self):
        self.assertEqual(compare(self.rows[::-1]), dict(outputs=240, generated_ids=2738,
                         digest=REFERENCE, differences=[]))

    def test_missing_duplicate_or_wrong_type(self):
        for broken in (self.rows[:-1], self.rows[1:]+[self.rows[1]],
                       [[*self.rows[0][:2], [True]]]+self.rows[1:]):
            with self.assertRaises(ValueError):
                compare(broken)

    def test_different_last_id(self):
        key, first, ids = next(row for row in self.rows if len(row[2]) > 3)
        ids[-1] += 1
        result = compare(self.rows)
        self.assertNotEqual(result['digest'], REFERENCE)
        self.assertEqual(result['differences'], [dict(sha=key, first=first, step=len(ids))])
