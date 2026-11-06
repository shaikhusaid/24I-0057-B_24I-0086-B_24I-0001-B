import heapq
from bisect import bisect_right
from collections import deque
from functools import cmp_to_key


def adjacency(V, roads, closed=frozenset()):
    adj = [[] for _ in range(V)]
    for (no, u, v, minutes, cable) in roads:
        if no in closed:
            continue
        adj[u].append((v, minutes))
        adj[v].append((u, minutes))
    for a in adj:
        a.sort()
    return adj


def bfs(adj, src):
    dist = [-1] * len(adj)
    dist[src] = 0
    q = deque([src])
    while q:
        u = q.popleft()
        for v, _ in adj[u]:
            if dist[v] < 0:
                dist[v] = dist[u] + 1
                q.append(v)
    return dist


def dijkstra(adj, pen, src):
    INF = float("inf")
    d = [INF] * len(adj)
    d[src] = 0
    pq = [(0, src)]
    while pq:
        du, u = heapq.heappop(pq)
        if du != d[u]:
            continue
        for v, m in adj[u]:
            nd = du + m + pen[v]
            if nd < d[v]:
                d[v] = nd
                heapq.heappush(pq, (nd, v))
    return d


# cheapest cost among the routes that use the fewest roads
def fewest_roads_cost(adj, pen, src):
    dist = bfs(adj, src)
    INF = float("inf")
    c = [INF] * len(adj)
    c[src] = 0
    layers = {}
    for v, d in enumerate(dist):
        if d >= 0:
            layers.setdefault(d, []).append(v)
    for d in sorted(layers):
        for u in layers[d]:
            for v, m in adj[u]:
                if dist[v] == d + 1 and c[u] + m + pen[v] < c[v]:
                    c[v] = c[u] + m + pen[v]
    return c


def kmp_positions(text, pat):
    m = len(pat)
    if m == 0:
        return []
    fail = [0] * m
    k = 0
    for i in range(1, m):
        while k and pat[i] != pat[k]:
            k = fail[k - 1]
        if pat[i] == pat[k]:
            k += 1
        fail[i] = k
    out, k = [], 0
    for i, ch in enumerate(text):
        while k and ch != pat[k]:
            k = fail[k - 1]
        if ch == pat[k]:
            k += 1
        if k == m:
            out.append(i - m + 1)
            k = fail[k - 1]
    return out


def edit_distance(a, b):
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        ai = a[i - 1]
        for j in range(1, len(b) + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ai != b[j - 1]))
        prev = cur
    return prev[len(b)]


def knapsack_dp(items, cap):
    f = [0] * (cap + 1)
    for w, v in items:
        for c in range(cap, w - 1, -1):
            if f[c - w] + v > f[c]:
                f[c] = f[c - w] + v
    return f[cap]


# ties by crate_id, ratio compared with cross multiplication
def greedy_by_ratio(crates, cap):
    def cmp(a, b):
        x, y = a[2] * b[1], b[2] * a[1]
        if x != y:
            return -1 if x > y else 1
        return -1 if a[0] < b[0] else (1 if a[0] > b[0] else 0)
    left, total = cap, 0
    for cid, w, v in sorted(crates, key=cmp_to_key(cmp)):
        if w <= left:
            left -= w
            total += v
    return total


def max_compatible_count(wins):
    last, count = -1, 0
    for wid, s, f, v in sorted(wins, key=lambda w: (w[2], w[0])):
        if s >= last:
            count += 1
            last = f
    return count


def max_compatible_value(wins):
    w = sorted(wins, key=lambda x: (x[2], x[0]))
    fin = [x[2] for x in w]
    best = [0] * (len(w) + 1)
    for j, (wid, s, f, v) in enumerate(w, 1):
        p = bisect_right(fin, s, 0, j - 1)
        best[j] = max(best[j - 1], best[p] + v)
    return best[-1]


def overlap_pairs(wins):
    ev = sorted((s, f) for _, s, f, _ in wins)
    c = 0
    for i, (s, f) in enumerate(ev):
        for j in range(i + 1, len(ev)):
            if ev[j][0] >= f:
                break
            c += 1
    return c


def rod_cutting(prices):
    L = len(prices)
    r = [0] * (L + 1)
    for n in range(1, L + 1):
        r[n] = max(prices[i - 1] + r[n - i] for i in range(1, n + 1))
    return r[L]


def manhattan(p, q):
    return abs(p[0] - q[0]) + abs(p[1] - q[1])


def held_karp(pts):
    n = len(pts)
    if n == 1:
        return 0
    INF = float("inf")
    full = 1 << (n - 1)
    dp = [[INF] * n for _ in range(full)]
    for j in range(1, n):
        dp[1 << (j - 1)][j] = manhattan(pts[0], pts[j])
    for mask in range(1, full):
        for j in range(1, n):
            cur = dp[mask][j]
            if cur == INF or not (mask >> (j - 1)) & 1:
                continue
            for k in range(1, n):
                if (mask >> (k - 1)) & 1:
                    continue
                nm = mask | (1 << (k - 1))
                c = cur + manhattan(pts[j], pts[k])
                if c < dp[nm][k]:
                    dp[nm][k] = c
    return min(dp[full - 1][j] + manhattan(pts[j], pts[0]) for j in range(1, n))


def nearest_neighbour_length(pts):
    n = len(pts)
    used = [False] * n
    used[0] = True
    cur, total = 0, 0
    for _ in range(n - 1):
        best, bi = None, -1
        for i in range(n):
            if not used[i]:
                d = manhattan(pts[cur], pts[i])
                if best is None or d < best:
                    best, bi = d, i
        used[bi] = True
        total += best
        cur = bi
    return total + manhattan(pts[cur], pts[0])


def min_vertex_cover_size(n, edges):
    masks = [(1 << u) | (1 << v) for u, v in edges]
    best = n
    for S in range(1 << n):
        pc = bin(S).count("1")
        if pc >= best:
            continue
        if all(S & m for m in masks):
            best = pc
    return best
