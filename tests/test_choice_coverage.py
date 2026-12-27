"""Test winner coverage separately from the optional label join."""
from collections import Counter
from itertools import product
import unittest

from veritas.choice_coverage import check_counts, summarize_choices, transitions


class ChoiceCoverageTest(unittest.TestCase):
    def test_fixed_rounds_can_agree_and_all_reverse_the_reference(self):
        for key in (0, 1):
            counts = Counter()
            outcomes = [0] + [1] * 9
            transitions(counts, [0] * 10, outcomes, 0, list(range(1, 10)), key)
            self.assertEqual(counts["wheel_missed_key_change_items"], 0)
            self.assertEqual(summarize_choices(outcomes, 0, list(range(1, 10)))["missed_keys"], 0)
            self.assertEqual(counts["correct_to_wrong_events" if key == 0 else "wrong_to_correct_events"], 9)

    def test_can_find_a_switch_but_miss_a_correct_answer(self):
        outcomes = [0, 1, 0, 2]
        coverage = summarize_choices(outcomes, 0, [1, 2])
        self.assertEqual(coverage, dict(reachable=3, sampled=2, changeable_keys=3, missed_keys=1))
        counts = Counter()
        transitions(counts, [0] * 4, outcomes, 0, [1, 2], 2)
        self.assertEqual(counts["wheel_missed_key_change_items"], 1)
        self.assertEqual(counts["only_wrong_to_wrong_items"], 0)
        self.assertEqual(counts["wrong_to_other_wrong_events"], 1)

    def test_count_changeable_keys_against_all_binary_outcomes(self):
        for wins in product(range(3), repeat=5):
            coverage = summarize_choices(wins, 0, [1, 2])
            changes = misses = 0
            for key in range(4):
                same = [(w == key) == (wins[0] == key) for w in wins]
                changes += not all(same)
                misses += all(same[:3]) and not all(same)
            self.assertEqual(coverage["changeable_keys"], changes)
            self.assertEqual(coverage["missed_keys"], misses)

    def test_offline_checks_are_necessary_but_not_sufficient(self):
        summary = dict(winner_change_items=0, top_tie_events=0,
                       items_missing_a_winner=0, winner_change_events=0)
        counts = dict(initial_correct=1, same_schedule_min_correct=1, same_schedule_max_correct=1,
                      correct_events=945, correct_to_wrong_items=0, wrong_to_correct_items=0,
                      only_wrong_to_wrong_items=0, correct_to_wrong_events=0,
                      wrong_to_correct_events=0, wrong_to_other_wrong_events=0,
                      top_tie_events=0, winner_change_items=0, wheel_missed_key_change_items=0)
        check_counts(counts, summary)
        for change in (dict(correct_events=946), dict(initial_correct=True),
                       dict(extraneous=0), dict(wheel_missed_key_change_items=1)):
            with self.assertRaises(ValueError):
                check_counts(dict(counts, **change), summary)
        # An internally consistent alternative requires source-backed verification.
        check_counts(dict(counts, initial_correct=0, same_schedule_min_correct=0,
                          same_schedule_max_correct=0, correct_events=0), summary)
