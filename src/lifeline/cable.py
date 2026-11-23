from .routes import bfs

# Module F: cheapest set of open roads linking every location reachable from the HQ


class UnionFind:
    def __init__(self, nodes):
        self.parent = {v: v for v in nodes}
        self.rank = {v: 0 for v in nodes}
        self.find_steps = 0
        self.unions = 0

    def find(self, x):
        root = x
        while self.parent[root] != root:
            root = self.parent[root]
            self.find_steps += 1
        while self.parent[x] != root:       # path compression
            self.parent[x], x = root, self.parent[x]
        return root

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1
        self.unions += 1
        return True


# open roads with both ends in the HQ's part, kept in road_no order
def _open_edges(adj, roads, nodes):
    inside = set(nodes)
    open_ids = set()
    for u in nodes:
        for v, m, r in adj[u]:
            open_ids.add(r)
    return [(r, u, v) for r, u, v, m, c in roads if r in open_ids and u in inside]


# counting sort by cable cost (integer keys), stable in road_no order: O(E + range)
def counting_sort(edges, cable, ops=None):
    if not edges:
        return []
    lo = min(cable[r] for r, u, v in edges)
    hi = max(cable[r] for r, u, v in edges)
    buckets = [[] for _ in range(hi - lo + 1)]
    for e in edges:
        buckets[cable[e[0]] - lo].append(e)
    out = [e for b in buckets for e in b]
    if ops is not None:
        ops["pre_key_reads"] = ops.get("pre_key_reads", 0) + len(edges)
        ops["pre_placements"] = ops.get("pre_placements", 0) + len(edges)
    return out


# primary: Kruskal on the HQ's part of the map with union-find. O(E alpha(V)) after the sort
def kruskal(adj, roads, src=0, ops=None):
    cable = {r: c for r, u, v, m, c in roads}
    hops, _ = bfs(adj, src)
    nodes = [v for v in range(len(adj)) if hops[v] >= 0]
    edges = counting_sort(_open_edges(adj, roads, nodes), cable, ops)
    uf = UnionFind(nodes)
    tree, total, examined = [], 0, 0
    for r, u, v in edges:
        examined += 1
        if uf.union(u, v):
            tree.append(r)
            total += cable[r]
            if len(tree) == len(nodes) - 1:
                break
    if ops is not None:
        ops["edges_examined"] = ops.get("edges_examined", 0) + examined
        ops["find_steps"] = ops.get("find_steps", 0) + uf.find_steps
        ops["unions"] = ops.get("unions", 0) + uf.unions
    return total, tree, nodes


# baseline: Prim with a plain array of keys, scanning for the minimum each step. O(V^2)
def prim_array(adj, roads, src=0, ops=None):
    cable = {r: c for r, u, v, m, c in roads}
    hops, _ = bfs(adj, src)
    nodes = [v for v in range(len(adj)) if hops[v] >= 0]
    INF = float("inf")
    key = {v: INF for v in nodes}
    via = {v: None for v in nodes}
    used = {v: False for v in nodes}
    key[src] = 0
    total, tree = 0, []
    scans = examined = 0
    for _ in range(len(nodes)):
        u, best = None, INF
        for v in nodes:
            scans += 1
            if not used[v] and key[v] < best:
                u, best = v, key[v]
        used[u] = True
        if via[u] is not None:
            tree.append(via[u])
            total += cable[via[u]]
        for v, m, r in adj[u]:
            examined += 1
            if not used[v] and cable[r] < key[v]:
                key[v] = cable[r]
                via[v] = r
    if ops is not None:
        ops["edges_examined"] = ops.get("edges_examined", 0) + examined
        ops["key_scans"] = ops.get("key_scans", 0) + scans
    return total, tree, nodes
