from .common import DRAW, range_tier, clamp


def gen_dims(rng, tier):
    n = rng.randint(*DRAW[range_tier(tier)]["stages"])
    dims = []
    for i in range(n + 1):
        if rng.random() < 0.5:
            dims.append(rng.randint(2, 12))
        else:
            dims.append(rng.randint(40, 100))
    return dims


def gen_drum(rng, tier):
    L = rng.randint(*DRAW[range_tier(tier)]["drum"])
    R = rng.randint(max(20, min(250, 8 * L)), max(60, min(450, 12 * L)))
    std = rng.randint(2, max(3, L // 4))
    prices = []
    for j in range(1, L + 1):
        p = (j * R) // L + rng.randint(-2, 3)
        if j % std == 0:
            p += rng.randint(2, max(3, R // 8))
        prices.append(clamp(p, 1, 500))
    if all(prices[j - 1] * 1 == prices[0] * j for j in range(1, L + 1)):
        prices[-1] = clamp(prices[-1] + 1, 1, 500) if prices[-1] < 500 else prices[-1] - 1
    return prices
