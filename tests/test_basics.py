import random
import unittest

import helpers  # noqa: F401
from lifeline.heap import MinHeap
from lifeline.sorting import merge_sort, upper_bound


class TestSortAndHeap(unittest.TestCase):
    def test_merge_sort_matches_sorted_and_is_stable(self):
        rng = random.Random(4)
        for n in [0, 1, 2, 3, 7, 64, 1000]:
            a = [(rng.randint(0, 9), i) for i in range(n)]
            out = merge_sort(a, lambda x, y: x[0] < y[0])
            self.assertEqual(out, sorted(a, key=lambda x: x[0]))

    def test_merge_sort_counts(self):
        ops = {}
        merge_sort(list(range(8)), lambda x, y: x < y, ops)
        self.assertEqual(ops["moves"], 8 * 3)        # every element placed once per level
        self.assertEqual(ops["comparisons"], 12)     # already sorted input: n/2 * log n

    def test_upper_bound(self):
        keys = [1, 3, 3, 3, 7]
        self.assertEqual([upper_bound(keys, x) for x in [0, 1, 3, 5, 7, 9]], [0, 1, 4, 4, 5, 5])

    def test_heap_pops_in_order(self):
        rng = random.Random(4)
        h = MinHeap()
        keys = [(rng.randint(0, 50), i) for i in range(500)]
        for k in keys:
            h.push(k, k[1])
        out = [h.pop()[0] for _ in range(len(keys))]
        self.assertEqual(out, sorted(keys))
        self.assertEqual(len(h), 0)


if __name__ == "__main__":
    unittest.main()
