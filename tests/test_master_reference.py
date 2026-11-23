import unittest

import helpers
from lifeline import inventory as A
from lifeline import routes as B
from lifeline import scheduling as C
from lifeline.sorting import merge_sort
from reference import dijkstra_heapq

# Reference tests on the master dataset: tier S claims (exhaustive optima) and the trap cases


def trap_cases(k):
    st = helpers.store()
    return [cid for cid in st.case_ids("X") if cid.endswith(f"-{k}")]


class TestTierSClaims(unittest.TestCase):
    def test_every_tier_s_claim(self):
        st = helpers.store()
        ids = st.case_ids("S")
        self.assertEqual(len(ids), 1429)
        for cid in ids:
            c = st.load(cid)
            items = [(r[0], r[2], r[3]) for r in c.crates]
            with self.subTest(case=cid):
                self.assertEqual(A.dp_knapsack(items, c.capacity)[0], c.claims["cargo_opt"])
                self.assertEqual(C.max_count(c.windows)[0], c.claims["window_count_opt"])
                self.assertEqual(C.max_value(c.windows)[0], c.claims["window_value_opt"])


class TestTrapCases(unittest.TestCase):
    def test_46_dock_order_sorts_correctly_in_n_log_n(self):
        st = helpers.store()
        for cid in trap_cases(46):
            c = st.load(cid)
            items = [(r[0], r[2], r[3]) for r in c.crates]
            ops = {}
            out = merge_sort(items, A.ratio_before, ops)
            with self.subTest(case=cid):
                self.assertTrue(all(not A.ratio_before(b, a) for a, b in zip(out, out[1:])))
                n = len(items)
                self.assertLessEqual(ops["comparisons"], n * n.bit_length())

    def test_47_greedy_falls_short_and_dp_is_feasible(self):
        st = helpers.store()
        worst = 1.0
        for cid in trap_cases(47):
            c = st.load(cid)
            items = [(r[0], r[2], r[3]) for r in c.crates]
            best, chosen = A.dp_knapsack(items, c.capacity)
            g, _ = A.greedy_ratio(items, c.capacity)
            w = {i[0]: i[1] for i in items}
            with self.subTest(case=cid):
                self.assertLessEqual(sum(w[x] for x in chosen), c.capacity)
                self.assertLessEqual(10 * g, 6 * best)
            worst = min(worst, g / best)
        self.assertLess(worst, 0.6)

    def test_48_cheapest_route_beats_fewest_roads(self):
        st = helpers.store()
        for cid in trap_cases(48):
            c = st.load(cid)
            adj = B.build_adj(c.V, c.roads)
            dist, _ = B.dijkstra(adj, c.penalty, 0)
            with self.subTest(case=cid):
                self.assertEqual(dist, dijkstra_heapq(c.V, c.roads, c.penalty, 0))
                ratios = []
                for t in c.targets:
                    r = B.plan_route(adj, c.penalty, 0, t)
                    ratios.append(r["fewest_cost"] / r["cost"])
                self.assertGreaterEqual(max(ratios), 1.5)

    def test_49_near_miss_cases_run_through_our_modules(self):
        # trap 49 targets the radio module (E, not chosen); our modules must still run on these cases
        st = helpers.store()
        for cid in trap_cases(49)[:10]:
            c = st.load(cid)
            items = [(r[0], r[2], r[3]) for r in c.crates]
            with self.subTest(case=cid):
                self.assertGreaterEqual(A.dp_knapsack(items, c.capacity)[0], A.greedy_ratio(items, c.capacity)[0])
                self.assertGreaterEqual(C.max_value(c.windows)[0], C.value_first(c.windows)[0])


if __name__ == "__main__":
    unittest.main()
