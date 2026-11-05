from itertools import combinations, permutations

import numpy as np


# tier S claims by brute force over every subset / order
def cargo_opt(weights, values, cap):
    W = np.zeros(1, dtype=np.int64)
    V = np.zeros(1, dtype=np.int64)
    for w, v in zip(weights, values):
        W = np.concatenate([W, W + w])
        V = np.concatenate([V, V + v])
    return int(V[W <= cap].max())


def window_opts(wins):
    n = len(wins)
    valid = np.ones(1, dtype=bool)
    cnt = np.zeros(1, dtype=np.int64)
    val = np.zeros(1, dtype=np.int64)
    for i, (s, f, v) in enumerate(wins):
        conf = 0
        for j in range(i):
            sj, fj, _ = wins[j]
            if not (f <= sj or fj <= s):
                conf |= 1 << j
        masks = np.arange(1 << i, dtype=np.int64)
        valid = np.concatenate([valid, valid & ((masks & conf) == 0)])
        cnt = np.concatenate([cnt, cnt + 1])
        val = np.concatenate([val, val + v])
    return int(cnt[valid].max()), int(val[valid].max())


def drum_opt(prices):
    L = len(prices)
    best = 0

    def parts(rem, maxp, acc):
        nonlocal best
        if rem == 0:
            best = max(best, acc)
            return
        for p in range(min(rem, maxp), 0, -1):
            parts(rem - p, p, acc + prices[p - 1])

    parts(L, L, 0)
    return best


def tour_opt(pts):
    n = len(pts)

    def d(a, b):
        return abs(pts[a][0] - pts[b][0]) + abs(pts[a][1] - pts[b][1])

    best = None
    for perm in permutations(range(1, n)):
        t = (0,) + perm
        L = sum(d(t[i], t[(i + 1) % n]) for i in range(n))
        if best is None or L < best:
            best = L
    return best


def cover_min(n, edges):
    for size in range(0, n + 1):
        for C in combinations(range(n), size):
            S = set(C)
            if all(u in S or v in S for u, v in edges):
                return size
    return n
