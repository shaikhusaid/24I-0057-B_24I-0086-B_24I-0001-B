from collections import deque

from .heap import MinHeap

# Module B: routes on today's map. A step u -> v costs minutes(u, v) + penalty(v).


# adjacency of the open roads, neighbours in ascending id
def build_adj(V, roads, blocked=frozenset(), minutes=None):
    adj = [[] for _ in range(V)]
    for road_no, u, v, m, cable in roads:
        if road_no in blocked:
            continue
        if not (0 <= u < V and 0 <= v < V) or u == v:
            raise ValueError(f"road {road_no} joins {u} and {v}: not two different locations 0..{V - 1}")
        mm = m if minutes is None else minutes[road_no]
        if mm < 1:
            raise ValueError(f"road {road_no} has {mm} minutes (must be at least 1)")
        adj[u].append((v, mm, road_no))
        adj[v].append((u, mm, road_no))
    for a in adj:
        a.sort()
    return adj


# level-by-level exploration: fewest roads, neighbours in ascending id
def bfs(adj, src, ops=None):
    V = len(adj)
    hops = [-1] * V
    parent = [None] * V
    hops[src] = 0
    q = deque([src])
    visited = examined = maxq = 0
    while q:
        if len(q) > maxq:
            maxq = len(q)
        u = q.popleft()
        visited += 1
        for v, m, r in adj[u]:
            examined += 1
            if hops[v] < 0:
                hops[v] = hops[u] + 1
                parent[v] = (u, r)
                q.append(v)
    if ops is not None:
        ops["nodes_visited"] = ops.get("nodes_visited", 0) + visited
        ops["edges_examined"] = ops.get("edges_examined", 0) + examined
        ops["max_queue"] = max(ops.get("max_queue", 0), maxq)
    return hops, parent


def reachable(adj, src, ops=None):
    hops, _ = bfs(adj, src, ops)
    return [v for v in range(len(adj)) if hops[v] >= 0]


# Dijkstra with our binary heap and lazy deletion: O((V + E) log V)
def dijkstra(adj, pen, src, ops=None):
    V = len(adj)
    INF = None
    dist = [INF] * V
    parent = [None] * V
    done = [False] * V
    dist[src] = 0
    h = MinHeap()
    h.push((0, src), src)
    visited = examined = relax = 0
    while len(h):
        (d, u), _ = h.pop()
        if done[u]:
            continue
        done[u] = True
        visited += 1
        for v, m, r in adj[u]:
            examined += 1
            if done[v]:
                continue
            relax += 1
            nd = d + m + pen[v]
            if dist[v] is None or nd < dist[v]:
                dist[v] = nd
                parent[v] = (u, r)
                h.push((nd, v), v)
    if ops is not None:
        ops["nodes_visited"] = ops.get("nodes_visited", 0) + visited
        ops["edges_examined"] = ops.get("edges_examined", 0) + examined
        ops["relaxations"] = ops.get("relaxations", 0) + relax
        h.report(ops)
    return dist, parent


# baseline: Bellman-Ford over all directed steps, stops early when nothing changes: O(V E)
def bellman_ford(adj, pen, src, ops=None):
    V = len(adj)
    dist = [None] * V
    parent = [None] * V
    dist[src] = 0
    steps = [(u, v, m, r) for u in range(V) for v, m, r in adj[u]]
    relax = passes = 0
    for _ in range(V - 1):
        passes += 1
        changed = False
        for u, v, m, r in steps:
            if dist[u] is None:
                continue
            relax += 1
            nd = dist[u] + m + pen[v]
            if dist[v] is None or nd < dist[v]:
                dist[v] = nd
                parent[v] = (u, r)
                changed = True
        if not changed:
            break
    if ops is not None:
        ops["relaxations"] = ops.get("relaxations", 0) + relax
        ops["passes"] = ops.get("passes", 0) + passes
        ops["edges_examined"] = ops.get("edges_examined", 0) + relax
    return dist, parent


def path_to(parent, src, dst):
    nodes, roads = [dst], []
    while nodes[-1] != src:
        u, r = parent[nodes[-1]]
        nodes.append(u)
        roads.append(r)
    nodes.reverse()
    roads.reverse()
    return nodes, roads


# cost of a given route, using the minutes of the roads it drives on
def route_cost(nodes, roads, adj, pen):
    total = 0
    for u, v, road in zip(nodes, nodes[1:], roads):
        m = next(mm for w, mm, r in adj[u] if r == road and w == v)
        total += m + pen[v]
    return total


# the decision of module B: cheapest route or None, plus reachable set and fewest-roads route
def plan_route(adj, pen, src, dst, method="dijkstra", ops=None):
    if not (0 <= src < len(adj) and 0 <= dst < len(adj)):
        raise ValueError(f"source {src} or destination {dst} is not a location 0..{len(adj) - 1}")
    fn = dijkstra if method == "dijkstra" else bellman_ford
    dist, parent = fn(adj, pen, src, ops)
    hops, hparent = bfs(adj, src, None)
    reach = [v for v in range(len(adj)) if hops[v] >= 0]
    if dist[dst] is None:
        return {"reachable": reach, "cost": None, "nodes": None, "roads": None,
                "fewest_nodes": None, "fewest_roads": None, "fewest_cost": None}
    nodes, roads = path_to(parent, src, dst)
    fn_nodes, fn_roads = path_to(hparent, src, dst)
    return {"reachable": reach, "cost": dist[dst], "nodes": nodes, "roads": roads,
            "fewest_nodes": fn_nodes, "fewest_roads": fn_roads,
            "fewest_cost": route_cost(fn_nodes, fn_roads, adj, pen)}
