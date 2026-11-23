import copy
import unittest

import helpers
from lifeline import routes as B
from lifeline import validation as V
from lifeline.campaign import run_campaign


class TestValidationLayer(unittest.TestCase):
    def setUp(self):
        self.case = helpers.store().load("4-07")

    def test_good_case_has_no_problems(self):
        self.assertEqual(V.check_case(self.case), [])

    def test_malformed_cases_are_refused(self):
        bad = copy.deepcopy(self.case)
        bad.roads[0] = (bad.roads[0][0], 0, 99, 5, 5)
        res = run_campaign(bad)
        self.assertTrue(res["refused"])
        self.assertEqual(res["days"], [])
        bad = copy.deepcopy(self.case)
        bad.alarms.append((999, 3, 11))
        self.assertTrue(run_campaign(bad)["refused"])
        bad = copy.deepcopy(self.case)
        bad.targets[1] = 0
        self.assertTrue(any("target" in p for p in V.check_case(bad)))
        bad = copy.deepcopy(self.case)
        bad.waves[0].append(12345)
        self.assertTrue(any("wave" in p for p in V.check_case(bad)))

    def test_route_check_catches_blocked_road_and_wrong_cost(self):
        roads = [(0, 0, 1, 5, 1), (1, 1, 2, 5, 1)]
        adj = B.build_adj(3, roads)
        good = {"nodes": [0, 1, 2], "roads": [0, 1], "cost": 10}
        self.assertEqual(V.check_route(good, adj, [0, 0, 0], 0, 2, set()), [])
        self.assertTrue(V.check_route(good, adj, [0, 0, 0], 0, 2, {1}))
        self.assertTrue(V.check_route(dict(good, cost=9), adj, [0, 0, 0], 0, 2, set()))

    def test_load_check_catches_overweight(self):
        weight, value = {1: 6, 2: 5}, {1: 10, 2: 10}
        self.assertEqual(V.check_load([1], weight, value, 10, 10), [])
        self.assertTrue(V.check_load([1, 2], weight, value, 10, 20))
        self.assertTrue(V.check_load([1, 1], weight, value, 20, 20))

    def test_window_check_catches_overlap_but_allows_touching(self):
        wins = [(1, 0, 60, 1), (2, 60, 90, 1), (3, 59, 70, 1)]
        self.assertEqual(V.check_windows([1, 2], wins, {1, 2, 3}), [])
        self.assertTrue(V.check_windows([1, 3], wins, {1, 2, 3}))
        self.assertTrue(V.check_windows([1], wins, {2, 3}))

    def test_cable_check_catches_cycle_and_missing_location(self):
        by_id = {0: (0, 0, 1, 1, 1), 1: (1, 1, 2, 1, 1), 2: (2, 0, 2, 1, 1)}
        self.assertEqual(V.check_cable([0, 1], by_id, [0, 1, 2]), [])
        self.assertTrue(V.check_cable([0], by_id, [0, 1, 2]))
        self.assertTrue(V.check_cable([0, 1, 2], by_id, [0, 1, 2]))

    def test_release_check_catches_wrong_order(self):
        alarms = [(1, 0, 3), (2, 0, 8)]
        self.assertEqual(V.check_release([(2, 0, 8, 0), (1, 0, 3, 1)], alarms), [])
        self.assertTrue(V.check_release([(1, 0, 3, 0), (2, 0, 8, 1)], alarms))
        self.assertTrue(V.check_release([(2, 0, 8, 0)], alarms))


if __name__ == "__main__":
    unittest.main()
