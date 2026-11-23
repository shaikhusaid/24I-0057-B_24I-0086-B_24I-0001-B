import unittest

import helpers
from lifeline.campaign import DAYS, run_campaign, world_of
from reference import knapsack_brute

CASES = ["1-04", "1-24", "8-47", "6-48"]


class TestCampaign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        st = helpers.store()
        cls.cases = {cid: st.load(cid) for cid in CASES}
        cls.res = {cid: run_campaign(c) for cid, c in cls.cases.items()}

    def test_seven_days_and_no_failed_checks(self):
        for cid, r in self.res.items():
            with self.subTest(case=cid):
                self.assertEqual(len(r["days"]), 7)
                self.assertEqual(r["total"]["problems"], 0)

    def test_day_rules_change_the_world(self):
        c = self.cases["1-24"]
        _, m1, p1 = world_of(c, DAYS[0])
        _, m2, _ = world_of(c, DAYS[1])
        _, _, p4 = world_of(c, DAYS[3])
        r = c.roads[0][0]
        self.assertEqual(m2[r], -(-3 * m1[r] // 2))
        self.assertEqual(p4, [x * 2 if x >= 2 else x for x in p1])
        b6, _, _ = world_of(c, DAYS[5])
        self.assertEqual(b6, {r for w in c.waves for r in w})

    def test_waves_wrap_around(self):
        c = self.cases["1-04"]
        b5, _, _ = world_of(c, DAYS[4])
        self.assertEqual(b5, set(c.waves[3 % len(c.waves)]))

    def test_unavailable_windows_and_extra_alarms(self):
        c = self.cases["1-24"]
        for d in self.res["1-24"]["days"]:
            with self.subTest(day=d["day"]):
                for wid in d["windows"]["chosen"]:
                    self.assertNotEqual((wid + d["day"]) % 5, 0)
                extra = 1 if d["day"] in (2, 5) else 0
                self.assertEqual(d["alarms"]["released"], len(c.alarms) + extra)

    def test_no_loading_without_a_trip_or_on_day_7(self):
        for cid, r in self.res.items():
            for d in r["days"]:
                with self.subTest(case=cid, day=d["day"]):
                    if d["route"] is None or d["day"] == 7:
                        self.assertIsNone(d["load"])

    def test_delivered_crates_leave_the_depot(self):
        r = self.res["1-24"]
        loads = [d["load"] for d in r["days"] if d["load"]]
        for a, b in zip(loads, loads[1:]):
            self.assertEqual(b["stock_before"], a["stock_before"] - a["crates"])

    def test_values_follow_the_calendar(self):
        # replay 8-47 (13 crates): each day's load must be the brute-force optimum
        # of the remaining stock with that day's multipliers
        c = self.cases["8-47"]
        stock = list(c.crates)
        for d, day in zip(DAYS, self.res["8-47"]["days"]):
            if day["load"] is None:
                continue
            items = [(cid, w, v * d["values"].get(cat, 1)) for cid, cat, w, v, e, s in stock]
            with self.subTest(day=d["day"]):
                self.assertEqual(day["load"]["value"], knapsack_brute(items, c.capacity))
            taken = set(day["load"]["chosen"])
            stock = [s for s in stock if s[0] not in taken]

    def test_primary_never_worse_than_baseline(self):
        for cid, r in self.res.items():
            t = r["total"]
            with self.subTest(case=cid):
                self.assertGreaterEqual(t["load_value"], t["greedy_load_value"])
                self.assertGreaterEqual(t["window_value"], t["baseline_window_value"])
                self.assertLessEqual(t["route_cost"], t["fewest_route_cost"])


if __name__ == "__main__":
    unittest.main()
