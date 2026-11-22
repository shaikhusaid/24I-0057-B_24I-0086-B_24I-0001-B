import random
import unittest

import helpers  # noqa: F401
from lifeline import scheduling as C
from reference import windows_brute


def compatible(wins, chosen):
    by = {w[0]: w for w in wins}
    pick = sorted((by[i] for i in chosen), key=lambda w: w[1])
    return all(a[2] <= b[1] for a, b in zip(pick, pick[1:]))


class TestScheduling(unittest.TestCase):
    def test_touching_windows_are_compatible(self):
        wins = [(1, 0, 60, 5), (2, 60, 120, 5), (3, 120, 180, 5)]
        self.assertEqual(C.max_count(wins), (3, [1, 2, 3]))
        self.assertEqual(C.max_value(wins), (15, [1, 2, 3]))

    def test_value_first_is_not_optimal(self):
        # one long valuable window blocks two that are worth more together
        wins = [(1, 0, 100, 10), (2, 0, 50, 7), (3, 50, 100, 7)]
        self.assertEqual(C.max_value(wins)[0], 14)
        self.assertEqual(C.value_first(wins)[0], 10)

    def test_shortest_first_is_not_optimal(self):
        wins = [(1, 0, 10, 1), (2, 9, 12, 1), (3, 11, 20, 1)]
        self.assertEqual(C.max_count(wins)[0], 2)
        self.assertEqual(C.shortest_first(wins)[0], 1)

    def test_finish_ties_by_window_id(self):
        wins = [(5, 0, 10, 1), (2, 3, 10, 1)]
        self.assertEqual(C.max_count(wins), (1, [2]))

    def test_empty(self):
        self.assertEqual(C.max_count([]), (0, []))
        self.assertEqual(C.max_value([]), (0, []))
        self.assertEqual(C.value_first([]), (0, []))

    def test_malformed(self):
        with self.assertRaises(ValueError):
            C.max_count([(1, 50, 50, 3)])
        with self.assertRaises(ValueError):
            C.max_value([(1, 0, 50, -3)])

    def test_random_against_brute_force(self):
        rng = random.Random(4)
        for _ in range(300):
            n = rng.randint(0, 12)
            wins = []
            for i in range(n):
                s = rng.randint(0, 100)
                wins.append((i + 1, s, s + rng.randint(1, 40), rng.randint(0, 50)))
            bc, bv = windows_brute(wins)
            cnt, ch = C.max_count(wins)
            self.assertEqual(cnt, bc)
            self.assertTrue(compatible(wins, ch))
            val, ch = C.max_value(wins)
            self.assertEqual(val, bv)
            self.assertTrue(compatible(wins, ch))
            self.assertEqual(sum(w[3] for w in wins if w[0] in ch), val)
            g, ch = C.value_first(wins)
            self.assertTrue(compatible(wins, ch))
            self.assertLessEqual(g, val)
            g, ch = C.shortest_first(wins)
            self.assertTrue(compatible(wins, ch))
            self.assertLessEqual(g, cnt)


if __name__ == "__main__":
    unittest.main()
