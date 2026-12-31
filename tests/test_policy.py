import unittest

import numpy as np
import pandas as pd

from src.policy import daily_mask, stats


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.frame = pd.DataFrame({
            'user_uuid': ['a', 'b', 'c', 'd', 'e', 'f', 'g'],
            'trial_date': pd.Timestamp('2023-01-01'),
            'day': [1, 1, 1, 2, 2, 3, 3],
            'rule': [True, True, False, False, True, False, False],
            'target': [1, 0, 1, np.nan, 1, 1, 0],
        })

    def test_same_number_per_day(self):
        picked = daily_mask(self.frame, [.1, .2, .9, .8, .3, .9, .9])
        self.assertEqual(picked.groupby(self.frame['day']).sum().to_dict(), {1: 2, 2: 1, 3: 0})
        self.assertEqual(self.frame.loc[picked, 'user_uuid'].tolist(), ['b', 'c', 'd'])

    def test_ties_do_not_depend_on_row_order(self):
        shuffled = self.frame.sample(frac=1, random_state=1)
        first = set(self.frame.loc[daily_mask(self.frame, np.ones(7)), 'user_uuid'])
        second = set(shuffled.loc[daily_mask(shuffled, np.ones(7)), 'user_uuid'])
        self.assertEqual(first, second)

    def test_unknown_results_are_counted_separately(self):
        picked = daily_mask(self.frame, [.1, .2, .9, .8, .3, .9, .9])
        result = stats(self.frame, picked)
        self.assertEqual((result['selected'], result['hits'], result['unknown']), (3, 1, 1))
        self.assertEqual(result['hit_rate(%)'], 50)
        self.assertEqual(result['capture(%)'], 25)


if __name__ == '__main__':
    unittest.main()
