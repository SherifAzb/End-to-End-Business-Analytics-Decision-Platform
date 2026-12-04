import unittest

import _path  # noqa: F401
from ai import Limiter


class Clock:
    def __init__(self):
        self.now = 1_700_000_000.0

    def __call__(self):
        return self.now


class LimiterTests(unittest.TestCase):
    def test_global_per_minute_then_recovers(self):
        c = Clock()
        lim = Limiter(per_min=3, per_day=100, per_client_hour=100, clock=c)
        self.assertTrue(all(lim.allow(f'u{i}')[0] for i in range(3)))
        self.assertEqual(lim.allow('u9'), (False, 'busy'))
        c.now += 61
        self.assertTrue(lim.allow('u9')[0])

    def test_per_client_hour_does_not_block_others(self):
        c = Clock()
        lim = Limiter(per_min=1000, per_day=1000, per_client_hour=2, clock=c)
        self.assertTrue(lim.allow('a')[0] and lim.allow('a')[0])
        self.assertEqual(lim.allow('a'), (False, 'client'))
        self.assertTrue(lim.allow('b')[0])
        c.now += 3601
        self.assertTrue(lim.allow('a')[0])

    def test_daily_cap_and_new_day(self):
        c = Clock()
        lim = Limiter(per_min=1000, per_day=2, per_client_hour=1000, clock=c)
        self.assertTrue(lim.allow('a')[0] and lim.allow('b')[0])
        self.assertEqual(lim.allow('c'), (False, 'day'))
        c.now += 2 * 86400
        self.assertTrue(lim.allow('c')[0])

    def test_cost_counts_and_rejection_records_nothing(self):
        c = Clock()
        lim = Limiter(per_min=1000, per_day=1000, per_client_hour=3, clock=c)
        self.assertEqual(lim.allow('a', cost=4), (False, 'client'))
        self.assertTrue(lim.allow('a', cost=3)[0])
        self.assertFalse(lim.allow('a')[0])


if __name__ == '__main__':
    unittest.main()
