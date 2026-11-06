import numpy as np

from .common import DRAW, range_tier, clamp


def gen_sites(rng, tier):
    n = rng.randint(*DRAW[range_tier(tier)]["sites"])
    c = max(1, n // 25)
    centers = [(rng.randint(100, 900), rng.randint(100, 900)) for _ in range(c)]
    seen, pts = set(), []
    while len(pts) < n:
        if rng.random() < 0.8:
            cx, cy = rng.choice(centers)
            r = rng.randint(40, 200)
            p = (clamp(cx + rng.randint(-r, r), 0, 999), clamp(cy + rng.randint(-r, r), 0, 999))
        else:
            p = (rng.randint(0, 999), rng.randint(0, 999))
        if p not in seen:
            seen.add(p)
            pts.append(p)
    return pts


def tour_length(pts, t):
    n = len(t)
    return sum(abs(pts[t[i]][0] - pts[t[(i + 1) % n]][0]) +
               abs(pts[t[i]][1] - pts[t[(i + 1) % n]][1]) for i in range(n))


def nearest_neighbour(pts):
    X = np.array([p[0] for p in pts], dtype=np.int64)
    Y = np.array([p[1] for p in pts], dtype=np.int64)
    n = len(pts)
    BIG = np.int64(1) << 40
    used = np.zeros(n, dtype=bool)
    t, cur = [0], 0
    used[0] = True
    for _ in range(n - 1):
        d = np.abs(X - X[cur]) + np.abs(Y - Y[cur])
        d = np.where(used, BIG, d)
        cur = int(np.argmin(d))
        used[cur] = True
        t.append(cur)
    return t


# 2-opt only shortens the tour, so it never beats nearest neighbour in length
def two_opt(pts, t, max_passes=60):
    X = np.array([p[0] for p in pts], dtype=np.int64)
    Y = np.array([p[1] for p in pts], dtype=np.int64)
    T = np.array(t, dtype=np.int64)
    n = len(T)
    if n < 4:
        return t

    def D(a, b):
        return np.abs(X[a] - X[b]) + np.abs(Y[a] - Y[b])

    for _ in range(max_passes):
        improved = False
        for i in range(n - 2):
            a, b = T[i], T[i + 1]
            jmax = n - 1 if i > 0 else n - 2
            js = np.arange(i + 2, jmax + 1)
            if js.size == 0:
                continue
            c = T[js]
            d = T[(js + 1) % n]
            delta = D(a, c) + D(b, d) - D(a, b) - D(c, d)
            k = int(np.argmin(delta))
            if delta[k] < 0:
                j = int(js[k])
                T[i + 1:j + 1] = T[i + 1:j + 1][::-1].copy()
                improved = True
        if not improved:
            break
    return [int(x) for x in T]


def planted_tour(pts):
    t = two_opt(pts, nearest_neighbour(pts))
    assert t[0] == 0 and sorted(t) == list(range(len(pts)))
    return t, tour_length(pts, t)
