import random
import unittest

import helpers  # noqa: F401
from lifeline import inventory as A
from reference import knapsack_brute


def weight_of(items, chosen):
    w = {i[0]: i[1] for i in items}
    return sum(w[c] for c in chosen)


def value_of(items, chosen):
    v = {i[0]: i[2] for i in items}
    return sum(v[c] for c in chosen)


class TestKnapsack(unittest.TestCase):
    def test_hand_example(self):
        # best: 3 + 5 kg for 90; the greedy takes the 4 kg crate first (ratio 12.5), then only the 3 kg one fits: 80
        items = [(1, 3, 30), (2, 4, 50), (3, 5, 60)]
        self.assertEqual(A.dp_knapsack(items, 8), (90, [1, 3]))
        self.assertEqual(A.greedy_ratio(items, 8), (80, [2, 1]))

    def test_crate_exactly_at_capacity(self):
        self.assertEqual(A.dp_knapsack([(1, 10, 7)], 10), (7, [1]))
        self.assertEqual(A.greedy_ratio([(1, 10, 7)], 10), (7, [1]))

    def test_empty_and_zero_capacity(self):
        self.assertEqual(A.dp_knapsack([], 50), (0, []))
        self.assertEqual(A.dp_knapsack([(1, 3, 9)], 0), (0, []))
        self.assertEqual(A.greedy_ratio([(1, 3, 9)], 0), (0, []))

    def test_everything_too_heavy(self):
        self.assertEqual(A.dp_knapsack([(1, 30, 9), (2, 40, 9)], 20), (0, []))

    def test_ratio_ties_by_crate_id(self):
        # 10/2 and 15/3 are equal ratios: crate 4 comes before crate 7
        order = A.greedy_ratio([(7, 3, 15), (4, 2, 10)], 2)
        self.assertEqual(order, (10, [4]))

    def test_ratio_is_exact_not_float(self):
        # 1/3 and 333333333/999999999 are equal as fractions
        a, b = (1, 3, 1), (2, 999999999, 333333333)
        self.assertFalse(A.ratio_before(b, a))
        self.assertTrue(A.ratio_before(a, b))

    def test_malformed(self):
        with self.assertRaises(ValueError):
            A.dp_knapsack([(1, 0, 5)], 10)
        with self.assertRaises(ValueError):
            A.dp_knapsack([(1, 2, -5)], 10)
        with self.assertRaises(ValueError):
            A.greedy_ratio([(1, 2, 5)], -1)

    def test_random_against_brute_force(self):
        rng = random.Random(4)
        for _ in range(300):
            n = rng.randint(0, 12)
            items = [(i + 1, rng.randint(1, 20), rng.randint(0, 100)) for i in range(n)]
            cap = rng.randint(0, 80)
            best, chosen = A.dp_knapsack(items, cap)
            self.assertEqual(best, knapsack_brute(items, cap))
            self.assertLessEqual(weight_of(items, chosen), cap)
            self.assertEqual(value_of(items, chosen), best)
            g, gch = A.greedy_ratio(items, cap)
            self.assertLessEqual(weight_of(items, gch), cap)
            self.assertEqual(value_of(items, gch), g)
            self.assertLessEqual(g, best)

    def test_operation_counts(self):
        ops = {}
        A.dp_knapsack([(1, 2, 3), (2, 5, 4)], 10, ops)
        self.assertEqual(ops["cells"], 9 + 6)
        self.assertEqual(ops["items"], 2)


if __name__ == "__main__":
    unittest.main()
