from .common import (DRAW, range_tier, ceil_div, frac, knapsack_opt,
                     greedy_ratio_value)

# per category: weight range, value range, expiry range
PROFILE = {
    0: ((4, 14), (12, 60), (48, 720)),
    1: ((8, 20), (10, 45), (200, 999)),
    2: ((1, 6), (35, 100), (24, 900)),
    3: ((5, 18), (25, 90), (600, 999)),
    4: ((1, 20), (60, 100), (0, 999)),
}

# per case study: which categories must dominate the crates
MIX = {
    1: ((0, 1), 0.55, (0.58, 0.70), {2: 4, 3: 3, 4: 1}),
    2: ((2, 3), 0.45, (0.48, 0.60), {0: 3, 1: 3, 4: 1}),
    3: ((), 0.0, (0, 0), {0: 3, 1: 3, 2: 2, 3: 2, 4: 1}),
    4: ((4,), 0.10, (0.12, 0.20), {0: 1, 1: 1, 2: 1, 3: 1}),
    5: ((), 0.0, (0, 0), {0: 3, 1: 2, 2: 2, 3: 3, 4: 1}),
    6: ((2, 1), 0.55, (0.58, 0.70), {0: 3, 3: 2, 4: 1}),
}
CAPACITY_SHARE = {1: (0.20, 0.40), 2: (0.15, 0.35), 3: (0.20, 0.45),
                  4: (0.25, 0.50), 5: (0.15, 0.30), 6: (0.20, 0.40)}


def _categories(rng, scen, n):
    group, min_share, (lo, hi), rest = MIX[scen]
    cats = []
    if group:
        k = max(ceil_div(int(round(min_share * 100)) * n, 100),
                int(round(frac(rng, lo, hi) * n)))
        k = min(k, n)
        cats += [rng.choice(group) for _ in range(k)]
    keys = sorted(rest)
    cats += rng.choices(keys, weights=[rest[c] for c in keys], k=n - len(cats))
    rng.shuffle(cats)
    return cats


def _capacity(rng, scen, total):
    lo, hi = CAPACITY_SHARE[scen]
    cap = int(round(frac(rng, lo, hi) * total))
    cap = max(cap, ceil_div(total, 10), 1)
    cap = min(cap, (7 * total) // 10)
    return cap


def _serials(rng, n):
    return rng.sample(range(10_000_000, 100_000_000), n)


def gen_regular(rng, scen, tier, force_greedy_fails=False):
    n_lo, n_hi = DRAW[range_tier(tier)]["crates"]
    for _attempt in range(400):
        n = rng.randint(n_lo, n_hi)
        cats = _categories(rng, scen, n)
        crates = []
        for c in cats:
            (wl, wh), (vl, vh), (el, eh) = PROFILE[c]
            crates.append([c, rng.randint(wl, wh), rng.randint(vl, vh),
                           rng.randint(el, eh)])
        if scen == 6:
            p = max(ceil_div(n, 2), int(round(frac(rng, 0.52, 0.66) * n)))
            idx = set(rng.sample(range(n), p))
            for i in range(n):
                crates[i][3] = rng.randint(0, 300) if i in idx else rng.randint(301, 999)
        total = sum(c[1] for c in crates)
        cap = _capacity(rng, scen, total)
        if force_greedy_fails:
            w = [c[1] for c in crates]
            v = [c[2] for c in crates]
            if greedy_ratio_value(w, v, cap) >= knapsack_opt(w, v, cap):
                continue
        serial = _serials(rng, n)
        rows = [(i + 1, c[0], c[1], c[2], c[3], serial[i])
                for i, c in enumerate(crates)]
        return rows, cap
    raise RuntimeError("could not build crates with a failing greedy")


# trap 46: every field already sorted, many repeated keys
def gen_dock_order_trap(rng):
    n = rng.randint(1800, 2600)
    values = sorted((rng.randint(10, 100) for _ in range(n)), reverse=True)
    weights = sorted(rng.randint(1, 20) for _ in range(n))
    expiry = sorted(rng.randint(0, 999) for _ in range(n))
    serial = sorted(_serials(rng, n))
    cats = rng.choices([0, 1, 2, 3, 4], weights=[3, 2, 2, 3, 1], k=n)
    total = sum(weights)
    cap = _capacity(rng, 5, total)
    rows = [(i + 1, cats[i], weights[i], values[i], expiry[i], serial[i])
            for i in range(n)]
    return rows, cap


# trap 47: value/kg greedy gets at most 60% of the best load
def gen_best_looking_trap(rng):
    for _attempt in range(2000):
        d = rng.randint(1, 2)
        decoys = [(2, 1, rng.randint(10, 13)) for _ in range(d)]
        b = rng.randint(3, 6)
        bigs = [(1, 20, rng.randint(95, 100)) for _ in range(b)]
        cap = 40 + (d - 1)
        f = rng.randint(max(0, 12 - d - b), 19 - b)
        fillers = [(rng.choice((0, 3)), 20, rng.randint(10, 55)) for _ in range(f)]
        items = decoys + bigs + fillers
        n = len(items)
        total = sum(it[1] for it in items)
        if not (12 <= n <= 60) or 10 * cap < total or 10 * cap > 7 * total:
            continue
        rng.shuffle(items)
        w = [it[1] for it in items]
        v = [it[2] for it in items]
        g, opt = greedy_ratio_value(w, v, cap), knapsack_opt(w, v, cap)
        if 10 * g > 6 * opt:
            continue
        serial = _serials(rng, n)
        rows = []
        for i, (c, wt, val) in enumerate(items):
            exp = rng.randint(0, 300) if c in (1, 2) else rng.randint(301, 999)
            rows.append((i + 1, c, wt, val, exp, serial[i]))
        return rows, cap
    raise RuntimeError("trap 47 construction failed")
