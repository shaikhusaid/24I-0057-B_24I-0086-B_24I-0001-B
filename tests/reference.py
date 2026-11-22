import heapq
from itertools import combinations

# Trusted references, kept apart from src/. Brute force or library-based, small inputs only.


def knapsack_brute(items, cap):
    best = 0
    n = len(items)
    for mask in range(1 << n):
        w = v = 0
        for i in range(n):
            if mask >> i & 1:
                w += items[i][1]
                v += items[i][2]
        if w <= cap and v > best:
            best = v
    return best


def windows_brute(wins):
    best_count = best_value = 0
    n = len(wins)
    for mask in range(1 << n):
        pick = sorted((wins[i] for i in range(n) if mask >> i & 1), key=lambda w: w[1])
        if all(a[2] <= b[1] for a, b in zip(pick, pick[1:])):
            best_count = max(best_count, len(pick))
            best_value = max(best_value, sum(w[3] for w in pick))
    return best_count, best_value


# shortest costs with Python's heapq (independent of our heap)
def dijkstra_heapq(V, roads, pen, src, blocked=frozenset()):
    adj = [[] for _ in range(V)]
    for r, u, v, m, c in roads:
        if r not in blocked:
            adj[u].append((v, m))
            adj[v].append((u, m))
    dist = [None] * V
    dist[src] = 0
    pq = [(0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, m in adj[u]:
            nd = d + m + pen[v]
            if dist[v] is None or nd < dist[v]:
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return dist


# minimum spanning tree total by trying every subset of V-1 roads (tiny graphs)
def mst_brute(nodes, edges):
    best = None
    k = len(nodes) - 1
    for pick in combinations(edges, k):
        parent = {v: v for v in nodes}

        def find(x):
            while parent[x] != x:
                x = parent[x]
            return x
        ok = True
        for r, u, v, c in pick:
            a, b = find(u), find(v)
            if a == b:
                ok = False
                break
            parent[a] = b
        if ok:
            total = sum(c for *_, c in pick)
            best = total if best is None else min(best, total)
    return best if k > 0 else 0


# release order by direct simulation: scan all waiting alarms each tick
def release_scan(alarms):
    waiting, out = [], []
    rest = sorted(alarms, key=lambda a: (a[1], a[0]))
    t = rest[0][1] if rest else 0
    while rest or waiting:
        if not waiting and rest[0][1] > t:
            t = rest[0][1]
        while rest and rest[0][1] <= t:
            waiting.append(rest.pop(0))
        top = min(waiting, key=lambda a: (-a[2], a[1], a[0]))
        waiting.remove(top)
        out.append((top[0], top[1], top[2], t))
        t += 1
    return out
