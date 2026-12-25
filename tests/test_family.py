import unittest

from veritas.budget import read
from veritas.family_audit import BASE, lengths, summarize, verify
from veritas.seed_resample import compute


class FamilyTests(unittest.TestCase):
    def setUp(self):
        self.rows = read(BASE/"pairs.json")

    def test_matches(self):
        s = verify()
        self.assertEqual(s["flips_by_text"], dict(both=5, qwen_only=13, smol_only=19, neither=83))
        self.assertEqual(s["smol"]["alerts"]["14"], dict(flagged=58, caught=24, missed=0, other=34))
        self.assertEqual(s["smol_lengths"]["last_flip"], 2)
        self.assertEqual(s["smol_lengths"]["wrong_first_id_newline"], 11)
        for name, early, strict in (("qwen_original", 8, 8), ("qwen_fresh", 12, 11), ("smol", 24, 12)):
            data = s[name+"_lengths"]
            self.assertEqual(data["longest_correct"], 14)
            self.assertEqual((data["before_stop"], data["before_both"]), (early, strict))

    def test_seed_groups(self):
        self.assertEqual(compute(), dict(original=7, fresh=-6, difference=-13,
                         original_affected_seeds=12, fresh_affected_seeds=12,
                         resampled_difference=[-23, -3]))

    def test_pair_order(self):
        with self.assertRaises(ValueError):
            summarize(self.rows[:-1])
        self.rows[:2] = reversed(self.rows[:2])
        with self.assertRaises(ValueError):
            summarize(self.rows)

    def test_invalid_metadata(self):
        for field, value in (("target_width", 13), ("step", 0), ("size", 257),
                             ("text_sha", self.rows[1]["text_sha"])):
            with self.subTest(field=field), self.assertRaises(ValueError):
                summarize([dict(self.rows[0], **{field: value})]+self.rows[1:])

    def test_invalid_stop(self):
        self.rows[0]["full"]["newline"] = False
        with self.assertRaises(ValueError):
            summarize(self.rows)

    def test_delayed_flip(self):
        # Synthetic one-ID-per-character sequences. Whitespace can extend a correct line.
        target = "ABCDEF012345"
        a, b = target+"  \n", target+"  .\n"
        self.assertEqual(a[:14], b[:14])
        self.assertNotEqual(a[14], b[14])
        def arm(text):
            return dict(predicted=len(text), exact=text.strip() == target,
                        newline=True, eos=False, budget=False)
        pair = dict(full=arm(a), split=arm(b), common_prefix=14)
        self.assertEqual(lengths([pair])["last_flip"], 15)
        with self.assertRaises(ValueError):
            lengths([dict(pair, common_prefix=15)])
