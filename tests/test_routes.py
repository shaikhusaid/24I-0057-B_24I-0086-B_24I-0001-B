import random
import unittest

import helpers  # noqa: F401
from lifeline import routes as B
from reference import dijkstra_heapq

# HQ 0 -- 1 -- 3 is two roads but 1 has penalty 6; 0 -- 2 -- 4 -- 3 is three cheap roads
ROADS = [(0, 0, 1, 5, 1), (1, 1, 3, 5, 1), (2, 0, 2, 1, 1), (3, 2, 4, 1, 1), (4, 4, 3, 1, 1)]
PEN = [0, 6, 0, 0, 0]


def random_graph(rng, V, extra):
    roads, pairs = [], set()
    for v in range(1, V):
        u = rng.randrange(v)
        pairs.add((u, v))
    while len(pairs) < V - 1 + extra and len(pairs) < V * (V - 1) // 2:
        u, v = sorted(rng.sample(range(V), 2))
        pairs.add((u, v))
    for k, (u, v) in enumerate(sorted(pairs)):
        roads.append((k, u, v, rng.randint(1, 60), rng.randint(1, 100)))
    pen = [0] + [rng.choice([0, 1, 2, 4, 6]) for _ in range(V - 1)]
    return roads, pen


class TestRoutes(unittest.TestCase):
    def test_cheapest_is_not_fewest_roads(self):
        adj = B.build_adj(5, ROADS)
        r = B.plan_route(adj, PEN, 0, 3)
        self.assertEqual(r["cost"], 3)
        self.assertEqual(r["nodes"], [0, 2, 4, 3])
        self.assertEqual(r["fewest_nodes"], [0, 1, 3])
        self.assertEqual(r["fewest_cost"], 5 + 6 + 5 + 0)

    def test_costs_are_directed(self):
        adj = B.build_adj(5, ROADS)
        d, _ = B.dijkstra(adj, PEN, 1)
        self.assertEqual(d[0], 5)          # entering the HQ costs no penalty
        d, _ = B.dijkstra(adj, PEN, 0)
        self.assertEqual(d[1], 5 + 6)      # direct road 5 plus penalty 6 beats 0-2-4-3-1 (8 + 6)

    def test_blocked_road_and_unreachable(self):
        adj = B.build_adj(5, ROADS, blocked={0, 2})
        r = B.plan_route(adj, PEN, 0, 3)
        self.assertIsNone(r["cost"])
        self.assertIsNone(r["nodes"])
        self.assertEqual(r["reachable"], [0])

    def test_source_is_destination(self):
        adj = B.build_adj(5, ROADS)
        r = B.plan_route(adj, PEN, 0, 0)
        self.assertEqual((r["cost"], r["nodes"], r["roads"]), (0, [0], []))

    def test_bfs_neighbours_in_ascending_id(self):
        roads = [(0, 0, 2, 1, 1), (1, 0, 1, 1, 1), (2, 1, 3, 1, 1), (3, 2, 3, 1, 1)]
        adj = B.build_adj(4, roads)
        _, parent = B.bfs(adj, 0)
        self.assertEqual(parent[3][0], 1)  # reached first through location 1, not 2

    def test_minutes_override(self):
        adj = B.build_adj(5, ROADS, minutes={0: 8, 1: 8, 2: 2, 3: 2, 4: 2})
        self.assertEqual(B.dijkstra(adj, PEN, 0)[0][3], 6)

    def test_malformed(self):
        with self.assertRaises(ValueError):
            B.build_adj(3, [(0, 0, 3, 5, 1)])
        with self.assertRaises(ValueError):
            B.build_adj(3, [(0, 1, 1, 5, 1)])
        with self.assertRaises(ValueError):
            B.build_adj(3, [(0, 0, 1, 0, 1)])
        with self.assertRaises(ValueError):
            B.plan_route(B.build_adj(5, ROADS), PEN, 0, 9)

    def test_random_against_reference(self):
        rng = random.Random(4)
        for _ in range(200):
            V = rng.randint(1, 40)
            roads, pen = random_graph(rng, V, rng.randint(0, 2 * V))
            blocked = set(rng.sample(range(len(roads)), min(len(roads), rng.randint(0, 5))))
            adj = B.build_adj(V, roads, blocked)
            ref = dijkstra_heapq(V, roads, pen, 0, blocked)
            self.assertEqual(B.dijkstra(adj, pen, 0)[0], ref)
            self.assertEqual(B.bellman_ford(adj, pen, 0)[0], ref)
            hops, _ = B.bfs(adj, 0)
            self.assertEqual([h >= 0 for h in hops], [d is not None for d in ref])
            dst = rng.randrange(V)
            r = B.plan_route(adj, pen, 0, dst)
            if ref[dst] is not None:
                self.assertEqual(r["cost"], ref[dst])
                self.assertEqual(B.route_cost(r["nodes"], r["roads"], adj, pen), ref[dst])
                self.assertEqual(len(r["fewest_roads"]), hops[dst])
                self.assertGreaterEqual(r["fewest_cost"], r["cost"])


if __name__ == "__main__":
    unittest.main()
