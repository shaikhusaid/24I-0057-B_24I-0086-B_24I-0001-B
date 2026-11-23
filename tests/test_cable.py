import random
import unittest

import helpers  # noqa: F401
from lifeline import cable as F
from lifeline import routes as B
from reference import mst_brute
from test_routes import random_graph


class TestCable(unittest.TestCase):
    def test_hand_example(self):
        # square 0-1-2-3 with a diagonal: cheapest tree is 1 + 2 + 3
        roads = [(0, 0, 1, 1, 1), (1, 1, 2, 1, 2), (2, 2, 3, 1, 3), (3, 0, 3, 1, 9), (4, 0, 2, 1, 5)]
        adj = B.build_adj(4, roads)
        self.assertEqual(F.kruskal(adj, roads)[:2], (6, [0, 1, 2]))
        self.assertEqual(F.prim_array(adj, roads)[0], 6)

    def test_only_the_hq_part_is_linked(self):
        roads = [(0, 0, 1, 1, 4), (1, 2, 3, 1, 1)]
        adj = B.build_adj(4, roads)
        total, tree, nodes = F.kruskal(adj, roads)
        self.assertEqual((total, tree, nodes), (4, [0], [0, 1]))

    def test_blocked_roads_are_not_used(self):
        roads = [(0, 0, 1, 1, 1), (1, 1, 2, 1, 1), (2, 0, 2, 1, 50)]
        adj = B.build_adj(3, roads, blocked={1})
        self.assertEqual(F.kruskal(adj, roads)[:2], (51, [0, 2]))

    def test_single_location(self):
        adj = B.build_adj(1, [])
        self.assertEqual(F.kruskal(adj, []), (0, [], [0]))
        self.assertEqual(F.prim_array(adj, []), (0, [], [0]))

    def test_ties_by_road_no(self):
        roads = [(0, 0, 1, 1, 5), (1, 1, 2, 1, 5), (2, 0, 2, 1, 5)]
        adj = B.build_adj(3, roads)
        self.assertEqual(F.kruskal(adj, roads)[1], [0, 1])

    def test_random_against_brute_force(self):
        rng = random.Random(4)
        for _ in range(150):
            V = rng.randint(1, 7)
            roads, pen = random_graph(rng, V, rng.randint(0, 4))
            blocked = set(rng.sample(range(len(roads)), min(len(roads), rng.randint(0, 2))))
            adj = B.build_adj(V, roads, blocked)
            total, tree, nodes = F.kruskal(adj, roads)
            inside = set(nodes)
            edges = [(r, u, v, c) for r, u, v, m, c in roads if r not in blocked and u in inside and v in inside]
            self.assertEqual(total, mst_brute(nodes, edges))
            self.assertEqual(F.prim_array(adj, roads)[0], total)
            self.assertEqual(len(tree), len(nodes) - 1)


if __name__ == "__main__":
    unittest.main()
