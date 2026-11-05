from .common import DRAW, range_tier


def gen(rng, tier):
    n = rng.randint(*DRAW[range_tier(tier)]["rations"])
    vals = []
    for _ in range(n):
        r = rng.random()
        vals.append(rng.randint(1, 60) if r < 0.4 else rng.randint(100, 400) if r < 0.8 else rng.randint(500, 1000))
    # planted subset, its sum is the target
    size = rng.randint(max(1, n // 4), max(1, n // 2))
    planted = set(rng.sample(range(n), size))
    rows = [(i, vals[i], 1 if i in planted else 0) for i in range(n)]
    return rows, sum(vals[i] for i in planted)
