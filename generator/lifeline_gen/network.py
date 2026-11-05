import heapq
from collections import deque

import numpy as np

from .common import DRAW, range_tier, ceil_div, frac, clamp
import math

TYPE_SHARE = {1: (0.30, 0.10, 0.02), 2: (0.20, 0.18, 0.02),
              3: (0.32, 0.10, 0.02), 4: (0.22, 0.15, 0.03),
              5: (0.28, 0.12, 0.02), 6: (0.30, 0.20, 0.02)}
PEN_WEIGHTS = {1: None,
               2: (3, 3, 2, 2, 1), 3: (3, 2, 2, 2, 1), 4: (4, 3, 2, 1, 1),
               5: (2, 2, 2, 2, 2), 6: (3, 3, 2, 1, 1)}
PENALTIES = (0, 1, 2, 4, 6)
DEGREE = {1: (2.3, 3.0), 2: (2.05, 2.5), 3: (2.4, 3.4), 4: (3.7, 4.8),
          5: (2.05, 2.35), 6: (2.5, 3.5)}
MINUTE_BASE = {1: 14, 2: 22, 3: 12, 4: 6, 5: 20, 6: 10}


def e_bounds(scen, V, signature=True):
    lo, hi = V - 1, 3 * V
    if signature:
        if scen == 1:
            lo, hi = max(lo, ceil_div(11 * V, 10)), min(hi, (16 * V) // 10)
        elif scen == 2:
            lo, hi = max(lo, V), min(hi, (13 * V) // 10)
        elif scen == 4:
            lo = max(lo, ceil_div(7 * V, 4))
        elif scen == 5:
            hi = min(hi, (6 * V) // 5)
    hi = min(hi, V * (V - 1) // 2)
    return lo, hi


def adjacency(V, edges):
    adj = [[] for _ in range(V)]
    for i, (u, v) in enumerate(edges):
        adj[u].append((v, i))
        adj[v].append((u, i))
    for a in adj:
        a.sort()
    return adj


def bfs(V, adj, src, blocked=frozenset()):
    dist = [-1] * V
    dist[src] = 0
    dq = deque([src])
    while dq:
        u = dq.popleft()
        for v, r in adj[u]:
            if r in blocked or dist[v] != -1:
                continue
            dist[v] = dist[u] + 1
            dq.append(v)
    return dist


def dijkstra(V, adj, minutes, pen, src):
    INF = float("inf")
    d = [INF] * V
    d[src] = 0
    pq = [(0, src)]
    while pq:
        du, u = heapq.heappop(pq)
        if du > d[u]:
            continue
        for v, r in adj[u]:
            nd = du + minutes[r] + pen[v]
            if nd < d[v]:
                d[v] = nd
                heapq.heappush(pq, (nd, v))
    return d


def fewest_roads_min_cost(V, adj, minutes, pen, src):
    dist = bfs(V, adj, src)
    order = sorted((v for v in range(V) if dist[v] >= 0), key=lambda v: dist[v])
    INF = float("inf")
    c = [INF] * V
    c[src] = 0
    for u in order:
        for v, r in adj[u]:
            if dist[v] == dist[u] + 1:
                nc = c[u] + minutes[r] + pen[v]
                if nc < c[v]:
                    c[v] = nc
    return c


# Tarjan bridge finding (used to cut the Landslide corridor)
def bridges(V, adj):
    disc = [-1] * V
    low = [0] * V
    out, t = set(), 0
    for root in range(V):
        if disc[root] != -1:
            continue
        stack = [(root, -1, iter(adj[root]))]
        disc[root] = low[root] = t
        t += 1
        while stack:
            u, pr, it = stack[-1]
            advanced = False
            for v, r in it:
                if r == pr:
                    continue
                if disc[v] == -1:
                    disc[v] = low[v] = t
                    t += 1
                    stack.append((v, r, iter(adj[v])))
                    advanced = True
                    break
                low[u] = min(low[u], disc[v])
            if not advanced:
                stack.pop()
                if stack:
                    p = stack[-1][0]
                    low[p] = min(low[p], low[u])
                    if low[u] > disc[p]:
                        out.add(pr)
    return out


def _points(rng, V, scen):
    pos, seen = [], set()
    if scen == 4:
        gen = lambda: (rng.randint(0, 1000), rng.randint(0, 1000))
    elif scen == 2:
        gen = lambda: (rng.randint(0, 1000), rng.randint(400, 600))
    else:
        c = max(2, V // 10)
        centers = [(rng.randint(80, 920), rng.randint(80, 920)) for _ in range(c)]
        r = max(40, 600 // math.isqrt(c))

        def gen():
            cx, cy = centers[rng.randrange(c)]
            return (clamp(cx + rng.randint(-r, r), 0, 1000),
                    clamp(cy + rng.randint(-r, r), 0, 1000))
    while len(pos) < V:
        p = gen()
        if p not in seen:
            seen.add(p)
            pos.append(p)
    return pos


def _tree_and_extras(rng, pos, E, cap=None, forbid=frozenset()):
    V = len(pos)
    P = np.array(pos, dtype=np.int64)
    deg = np.zeros(V, dtype=np.int64)
    edges, have = [], set()
    BIG = np.int64(1) << 60
    for i in range(1, V):
        d = (P[:i, 0] - P[i, 0]) ** 2 + (P[:i, 1] - P[i, 1]) ** 2
        if cap is not None:
            d = np.where(deg[:i] >= cap, BIG, d)
        j = int(np.argmin(d))
        edges.append((j, i))
        have.add((j, i))
        deg[i] += 1
        deg[j] += 1
    if len(edges) < E:
        cand = []
        if V <= 80:
            for u in range(V):
                for v in range(u + 1, V):
                    cand.append((u, v))
        else:
            k = 8
            for u in range(V):
                d = (P[:, 0] - P[u, 0]) ** 2 + (P[:, 1] - P[u, 1]) ** 2
                d[u] = BIG
                # stable sort so ties give the same result on every numpy
                for v in np.argsort(d, kind="stable")[:k]:
                    v = int(v)
                    cand.append((min(u, v), max(u, v)))
            cand = sorted(set(cand))
        keyed = []
        for (u, v) in cand:
            d2 = int((P[u, 0] - P[v, 0]) ** 2 + (P[u, 1] - P[v, 1]) ** 2)
            keyed.append((d2 * (100 + rng.randint(0, 60)), u, v))
        keyed.sort()
        for _, u, v in keyed:
            if len(edges) >= E:
                break
            if (u, v) in have or u in forbid or v in forbid:
                continue
            if cap is not None and (deg[u] >= cap or deg[v] >= cap):
                continue
            edges.append((u, v))
            have.add((u, v))
            deg[u] += 1
            deg[v] += 1
    return edges


# Landslide: one highway with villages hanging off it
def _corridor(rng, V, E, cap=4):
    B = max(3, int(round(frac(rng, 0.55, 0.75) * V)))
    B = min(B, V)
    pos = []
    y = 500
    for i in range(B):
        y = clamp(y + rng.randint(-25, 25), 100, 900)
        pos.append(((i * 1000) // max(1, B - 1), y))
    edges = [(i, i + 1) for i in range(B - 1)]
    deg = [0] * V
    for u, v in edges:
        deg[u] += 1
        deg[v] += 1
    seen = set(pos)
    anchor = list(range(B))
    for j in range(B, V):
        for _ in range(100):
            if rng.random() < 0.75 or j == B:
                p = rng.randrange(B)
            else:
                p = rng.randrange(B, j)
            if deg[p] < cap:
                break
        else:
            p = next(q for q in range(j) if deg[q] < cap)
        anchor.append(anchor[p])
        while True:
            q = (clamp(pos[p][0] + rng.randint(-30, 30), 0, 1000),
                 clamp(pos[p][1] + rng.choice((-1, 1)) * rng.randint(15, 80), 0, 1000))
            if q not in seen:
                break
        seen.add(q)
        pos.append(q)
        edges.append((p, j))
        deg[p] += 1
        deg[j] += 1
    have = set(edges)
    extra = [(i, i + 2) for i in range(B - 2)]
    for j in range(B, V):
        for d in (-2, -1, 1, 2):
            i = anchor[j] + d
            if 0 <= i < B and (i, j) not in have:
                extra.append((i, j))
    rng.shuffle(extra)
    for (u, v) in extra:
        if len(edges) >= E:
            break
        if (u, v) in have or deg[u] >= cap or deg[v] >= cap:
            continue
        edges.append((u, v))
        have.add((u, v))
        deg[u] += 1
        deg[v] += 1
    return pos, edges


def _relabel(rng, pos, edges, keep=()):
    V = len(pos)
    rest = list(range(1, V))
    rng.shuffle(rest)
    perm = [0] + rest
    new_pos = [None] * V
    for old, new in enumerate(perm):
        new_pos[new] = pos[old]
    new_edges = sorted(tuple(sorted((perm[u], perm[v]))) for u, v in edges)
    return new_pos, new_edges, perm


def _road_attrs(rng, pos, edges, scen):
    lens = [math.isqrt((pos[u][0] - pos[v][0]) ** 2 + (pos[u][1] - pos[v][1]) ** 2)
            for u, v in edges]
    med = max(1, sorted(lens)[len(lens) // 2])
    base = MINUTE_BASE[scen]
    minutes, cable = [], []
    for L in lens:
        m = (base * L) // med + rng.randint(-(base // 4) - 1, base // 4 + 1)
        minutes.append(clamp(m, 1, 60))
        c = (30 * L) // med + rng.randint(-6, 6)
        cable.append(clamp(c, 1, 100))
    return minutes, cable


def _types_penalties(rng, V, scen):
    fs, fh, fd = TYPE_SHARE[scen]
    m = V - 1
    nS = max(1, int(round(fs * m)))
    nH = max(1, int(round(fh * m)))
    if scen == 3:
        nS = max(nS, ceil_div(V, 4))
    while nS + nH < 3:
        nS += 1
    nD = min(int(round(fd * m)), m - nS - nH)
    types = ["D"] + ["S"] * nS + ["H"] * nH + ["D"] * nD + ["J"] * (m - nS - nH - nD)
    rest = types[1:]
    rng.shuffle(rest)
    types = ["D"] + rest
    pen = [0] * V
    if scen == 1:
        high = max(ceil_div(4 * V, 10), int(round(frac(rng, 0.45, 0.60) * V)))
        high = min(high, V - 1)
        hi_nodes = set(rng.sample(range(1, V), high))
        for v in range(1, V):
            pen[v] = rng.choice((2, 2, 4, 4, 6)) if v in hi_nodes else rng.choice((0, 1))
    else:
        w = PEN_WEIGHTS[scen]
        for v in range(1, V):
            pen[v] = rng.choices(PENALTIES, weights=w)[0]
    return types, pen


def _pick_targets(rng, types, hop, must=None):
    cand = [v for v in range(1, len(types)) if types[v] in "SH" and hop[v] > 0]
    cand.sort(key=lambda v: (-hop[v], v))
    pool = cand[:max(3, (len(cand) + 1) // 2)]
    picks = [] if must is None else [must]
    rest = [v for v in pool if v not in picks]
    picks += rng.sample(rest, 3 - len(picks))
    rng.shuffle(picks)
    return picks


WAVE_SHARE = {1: (0.04, 0.09), 2: (0.02, 0.06), 3: (0.03, 0.08),
              4: (0.02, 0.06), 5: (0.02, 0.05), 6: (0.02, 0.05)}


# each wave closes the roads nearest to one random point
def _waves(rng, pos, edges, nw, reserved=None, scen=1):
    E = len(edges)
    cap = max(1, E // 4)
    used = set() if reserved is None else {reserved}
    mids = [(pos[u][0] + pos[v][0], pos[u][1] + pos[v][1]) for u, v in edges]
    waves = []
    lo, hi = WAVE_SHARE[scen]
    for _ in range(nw):
        size = rng.randint(1, max(1, min(cap, int(round(E * frac(rng, lo, hi))))))
        cx, cy = pos[rng.randrange(len(pos))]
        order = sorted((i for i in range(E) if i not in used),
                       key=lambda i: ((mids[i][0] - 2 * cx) ** 2 + (mids[i][1] - 2 * cy) ** 2, i))
        take = order[:size]
        used.update(take)
        waves.append(sorted(take))
    if reserved is not None:
        wi = rng.randrange(nw)
        if len(waves[wi]) >= cap:
            waves[wi].pop()
        waves[wi] = sorted(waves[wi] + [reserved])
    return waves


class Network:
    def __init__(self, types, pen, edges, minutes, cable, waves, targets, pos):
        self.types, self.pen, self.edges = types, pen, edges
        self.minutes, self.cable, self.waves = minutes, cable, waves
        self.targets, self.pos = targets, pos

    @property
    def V(self):
        return len(self.types)


def build(rng, scen, tier, signature=True, force_route_trap=False):
    rt = range_tier(tier)
    for _attempt in range(500):
        V = rng.randint(*DRAW[rt]["V"])
        lo, hi = e_bounds(scen, V, signature)
        dl, dh = DEGREE[scen]
        E = clamp(int(round(frac(rng, dl, dh) * V / 2)), lo, hi)
        if scen == 5:
            pos, edges = _corridor(rng, V, E)
            if len(edges) < lo:
                continue
        else:
            pos = _points(rng, V, scen)
            edges = _tree_and_extras(rng, pos, E)
        pos, edges, _ = _relabel(rng, pos, edges)
        minutes, cable = _road_attrs(rng, pos, edges, scen)
        types, pen = _types_penalties(rng, V, scen)
        adj = adjacency(V, edges)
        hop = bfs(V, adj, 0)
        nw = rng.randint(3, 5) if scen in (1, 3, 5) else rng.randint(2, 5)
        if scen == 5:
            br = bridges(V, adj)
            cand = [v for v in range(1, V) if types[v] in "SH"]
            cand.sort(key=lambda v: (-hop[v], v))
            far = None
            for v in cand[:max(3, len(cand) // 2)]:
                path, x = [], v
                while x != 0:
                    for y, r in adj[x]:
                        if hop[y] == hop[x] - 1:
                            path.append(r)
                            x = y
                            break
                on_path = [r for r in path if r in br]
                if on_path:
                    far, cut = v, rng.choice(on_path)
                    break
            if far is None:
                continue
            targets = _pick_targets(rng, types, hop, must=far)
            waves = _waves(rng, pos, edges, nw, reserved=cut, scen=scen)
            deg = [len(a) for a in adj]
            if max(deg) > 4 or max(hop) < V // 4:
                continue
            closed = frozenset(r for w in waves for r in w)
            h2 = bfs(V, adj, 0, closed)
            if all(h2[t] >= 0 for t in targets):
                continue
        else:
            targets = _pick_targets(rng, types, hop)
            waves = _waves(rng, pos, edges, nw, scen=scen)
        if force_route_trap:
            c_hop = fewest_roads_min_cost(V, adj, minutes, pen, 0)
            c_min = dijkstra(V, adj, minutes, pen, 0)
            if not any(c_hop[t] > c_min[t] for t in targets):
                continue
        return Network(types, pen, edges, minutes, cable, waves, targets, pos)
    raise RuntimeError(f"network construction failed (scenario {scen}, tier {tier})")


# trap 48: long embankment where the fewest-roads route is much dearer
def build_trap48(rng):
    for _attempt in range(50):
        V = rng.randint(1800, 2400)
        B = int(round(0.78 * V))
        p = rng.randint(30, 40)
        pos, edges = [], []
        y = 500
        for i in range(B):
            y = clamp(y + rng.randint(-20, 20), 50, 950)
            pos.append(((i * 1000) // (B - 1), y))
        edges += [(i, i + 1) for i in range(B - 1)]
        a, b = B, B + 1
        pos += [(pos[p // 3][0], 980), (pos[2 * p // 3][0], 990)]
        edges += [(0, a), (a, b), (b, p)]
        deg = [0] * V
        for u, v in edges:
            deg[u] += 1
            deg[v] += 1
        seen = set(pos)
        anchor = list(range(B)) + [0, 0]
        for j in range(B + 2, V):
            for _ in range(100):
                par = rng.randrange(B) if rng.random() < 0.8 or j == B + 2 else rng.randrange(B + 2, j)
                if deg[par] < 4:
                    break
            anchor.append(anchor[par])
            while True:
                q = (clamp(pos[par][0] + rng.randint(-15, 15), 0, 1000),
                     clamp(pos[par][1] + rng.choice((-1, 1)) * rng.randint(10, 60), 0, 1000))
                if q not in seen:
                    break
            seen.add(q)
            pos.append(q)
            edges.append((par, j))
            deg[par] += 1
            deg[j] += 1
        protected = set(range(0, p + 3)) | {a, b}
        have = set(edges)
        target_E = int(round(1.15 * V))
        extra = [(i, i + 2) for i in range(p + 3, B - 2) if rng.random() < 0.12]
        for j in range(B + 2, V):
            for d in (-2, -1, 1, 2):
                i = anchor[j] + d
                if p + 3 <= i < B and rng.random() < 0.5:
                    extra.append((i, j))
        rng.shuffle(extra)
        for (u, v) in extra:
            if len(edges) >= target_E:
                break
            if (u, v) in have or u in protected or v in protected:
                continue
            if deg[u] >= 4 or deg[v] >= 4:
                continue
            edges.append((u, v))
            have.add((u, v))
            deg[u] += 1
            deg[v] += 1
        types = ["D"] + ["J"] * (V - 1)
        pen = [0] * V
        for v in range(1, V):
            r = rng.random()
            types[v] = "S" if r < 0.30 else "H" if r < 0.40 else "J"
            pen[v] = rng.choice((0, 1, 2, 2, 4, 6))
        for v in range(1, p):
            pen[v] = 0
        types[p], pen[p] = rng.choice("SH"), 1
        types[a] = types[b] = "J"
        pen[a] = pen[b] = 6
        idx = {e: i for i, e in enumerate(edges)}
        minutes, cable = _road_attrs(rng, pos, edges, 1)
        for i in range(p):
            minutes[idx[(i, i + 1)]] = rng.randint(1, 2)
        for e in ((0, a), (a, b), (b, p)):
            minutes[idx[e]] = rng.randint(56, 60)
        rest = list(range(1, V))
        rng.shuffle(rest)
        perm = [0] + rest
        n_types, n_pen, n_pos = [None] * V, [0] * V, [None] * V
        for old in range(V):
            n_types[perm[old]] = types[old]
            n_pen[perm[old]] = pen[old]
            n_pos[perm[old]] = pos[old]
        triples = sorted((tuple(sorted((perm[u], perm[v]))), minutes[i], cable[i])
                         for i, (u, v) in enumerate(edges))
        n_edges = [t[0] for t in triples]
        n_min = [t[1] for t in triples]
        n_cab = [t[2] for t in triples]
        T = perm[p]
        adj = adjacency(V, n_edges)
        hop = bfs(V, adj, 0)
        targets = _pick_targets(rng, n_types, hop, must=T)
        waves = _waves(rng, n_pos, n_edges, rng.randint(3, 5), scen=1)
        c_hop = fewest_roads_min_cost(V, adj, n_min, n_pen, 0)
        c_min = dijkstra(V, adj, n_min, n_pen, 0)
        far = max(range(V), key=lambda v: hop[v])
        diam_lb = max(bfs(V, adj, far))
        if 2 * c_hop[T] >= 3 * c_min[T] and diam_lb >= 500 and min(hop) >= 0:
            return Network(n_types, n_pen, n_edges, n_min, n_cab, waves, targets, n_pos)
    raise RuntimeError("trap 48 construction failed")
