from .common import DRAW, range_tier, frac

# rules per switch for tiers M and L, chosen by case number mod 3
BANDS = {1: (2.6, 3.35), 0: (3.7, 4.6), 2: (4.95, 5.9)}


def _ok(k, tier, r, m):
    if tier in ("M", "L"):
        b = k % 3
        if b == 1:
            return 25 * m <= 10 * r < 35 * m
        if b == 0:
            return 35 * m <= 10 * r <= 48 * m
        return 48 * m < 10 * r <= 60 * m
    return 20 * m <= 10 * r <= 60 * m


def gen(rng, k, tier):
    rt = range_tier(tier)
    while True:
        m = rng.randint(*DRAW[rt]["safety"])
        lo, hi = BANDS[k % 3] if tier in ("M", "L") else (2.2, 5.8)
        r = int(round(frac(rng, lo, hi) * m))
        if _ok(k, tier, r, m):
            break
    planted = [rng.randint(0, 1) for _ in range(m)]
    rules = []
    for _ in range(r):
        vs = rng.sample(range(1, m + 1), 3)
        lits = [v if rng.random() < 0.5 else -v for v in vs]
        # rule false under the planted values: flip one literal to make it true
        if not any((l > 0) == (planted[abs(l) - 1] == 1) for l in lits):
            i = rng.randrange(3)
            lits[i] = -lits[i]
        rules.append(tuple(lits))
    return m, rules, planted
