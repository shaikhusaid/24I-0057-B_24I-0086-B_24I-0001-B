from .common import DRAW, range_tier, frac, clamp

PRIO_W = {1: (3, 4, 5, 6, 7, 7, 6, 5, 4, 3), 2: (1, 1, 2, 2, 3, 5, 7, 8, 8, 7),
          3: (3, 4, 5, 6, 7, 7, 6, 5, 4, 3), 4: (3, 4, 5, 6, 6, 6, 5, 5, 4, 4),
          5: (3, 4, 5, 6, 7, 7, 6, 5, 4, 3), 6: (4, 5, 6, 6, 6, 5, 5, 4, 3, 2)}


def gen(rng, scen, tier):
    lo, hi = DRAW[range_tier(tier)]["alarms"]
    n = rng.randint(lo, hi)
    r = frac(rng, 1.55, 1.75) if scen == 4 else frac(rng, 1.25, 1.75)
    T = max(1, int(round(n / r)))
    lo_r = 15 if scen == 4 else 12
    while 10 * n < lo_r * T:
        T -= 1
    while 10 * n > 18 * T:
        T += 1
    weights = [1.0] * T
    burst_ticks = set()
    if scen in (2, 4):
        for _ in range(max(1, T // 60)):
            c = rng.randrange(T)
            for d in range(0, 6):
                if c + d < T:
                    weights[c + d] += 6.0 / (d + 1)
                    burst_ticks.add(c + d)
    middle = rng.choices(range(T), weights=weights, k=max(0, n - 2)) if n > 2 else []
    ticks = sorted([0] + middle + ([T - 1] if n > 1 else []))
    pw = PRIO_W[scen]
    prios = []
    for t in ticks:
        p = rng.choices(range(1, 11), weights=pw)[0]
        if t in burst_ticks:
            p = clamp(p + 2, 1, 10)
        prios.append(p)
    if range_tier(tier) != "S" or rng.random() < 0.5:
        prios[rng.randrange(1, n)] = 1
    if scen == 2:
        need = 6 * n + max(1, n // 20) - sum(prios)
        while need > 0:
            i = rng.randrange(n)
            if 1 < prios[i] < 10:
                prios[i] += 1
                need -= 1
    if range_tier(tier) != "S":
        missing = [p for p in range(1, 11) if p not in prios]
        while len(set(prios)) < 6 and missing:
            p = missing.pop()
            i = rng.randrange(n)
            if prios.count(prios[i]) > 1:
                prios[i] = p
    return [(i + 1, ticks[i], prios[i]) for i in range(n)]
