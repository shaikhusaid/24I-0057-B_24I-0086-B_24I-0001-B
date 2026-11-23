import random
import unittest

import helpers  # noqa: F401
from lifeline import alarms as D
from reference import release_scan


class TestAlarms(unittest.TestCase):
    def test_urgency_order_and_ties(self):
        # tick 0: alarms 1 (p5) and 2 (p9); tick 1: alarm 3 (p9) arrives later than 2
        alarms = [(1, 0, 5), (2, 0, 9), (3, 1, 9)]
        out = D.release_heap(alarms)
        self.assertEqual([(a, r) for a, _, _, r in out], [(2, 0), (3, 1), (1, 2)])

    def test_same_priority_same_tick_by_id(self):
        out = D.release_heap([(7, 0, 4), (3, 0, 4)])
        self.assertEqual([a[0] for a in out], [3, 7])

    def test_one_release_per_tick_and_idle_gap(self):
        out = D.release_heap([(1, 0, 1), (2, 0, 1), (3, 50, 1)])
        self.assertEqual([r for *_, r in out], [0, 1, 50])

    def test_empty_queue(self):
        self.assertEqual(D.release_heap([]), [])
        self.assertEqual(D.release_sorted_list([]), [])
        self.assertEqual(D.wait_stats([])["released"], 0)

    def test_extra_alarm_with_new_id_at_tick_0(self):
        alarms = [(1, 0, 5), (2, 1, 5), (3, 2, 5), (4, 0, 10)]
        self.assertEqual(D.release_heap(alarms)[0][0], 4)

    def test_malformed(self):
        with self.assertRaises(ValueError):
            D.release_heap([(1, 0, 11)])
        with self.assertRaises(ValueError):
            D.release_heap([(1, 0, 5), (1, 3, 5)])
        with self.assertRaises(ValueError):
            D.release_sorted_list([(1, -1, 5)])

    def test_random_against_reference(self):
        rng = random.Random(4)
        for _ in range(200):
            n = rng.randint(0, 60)
            t, alarms = 0, []
            for i in range(n):
                t += rng.choice([0, 0, 1, 2, 5])
                alarms.append((i + 1, t, rng.randint(1, 10)))
            rng.shuffle(alarms)
            ref = release_scan(alarms)
            self.assertEqual(D.release_heap(alarms), ref)
            self.assertEqual(D.release_sorted_list(alarms), ref)


if __name__ == "__main__":
    unittest.main()
