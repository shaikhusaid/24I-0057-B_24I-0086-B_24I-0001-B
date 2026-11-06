from .common import DRAW, range_tier, clamp


# pairs where one window ends exactly when another starts
def touching_pairs(wins):
    starts = {}
    for i, (s, f, _) in enumerate(wins):
        starts.setdefault(s, []).append(i)
    c = 0
    for i, (s, f, _) in enumerate(wins):
        c += sum(1 for j in starts.get(f, []) if j != i)
    return c


def overlap_pairs(wins):
    ev = sorted(((s, f) for s, f, _ in wins))
    c = 0
    for i in range(len(ev)):
        si, fi = ev[i]
        for j in range(i + 1, len(ev)):
            if ev[j][0] >= fi:
                break
            c += 1
    return c


def _one(rng, scen, centers):
    if scen == 3:
        dur = rng.randint(5, 90)
        c = rng.choice(centers)
        s = clamp(c + rng.randint(-50, 50), 0, 1440 - dur)
    else:
        r = rng.random()
        dur = rng.randint(5, 60) if r < 0.3 else rng.randint(60, 240) if r < 0.8 else rng.randint(240, 480)
        s = rng.randint(0, 1440 - dur)
    val = clamp(dur // 6 + rng.randint(-15, 40), 1, 100)
    return [s, s + dur, val]


def gen(rng, scen, tier):
    lo, hi = DRAW[range_tier(tier)]["windows"]
    for _attempt in range(300):
        n = rng.randint(lo, hi)
        k = max(2, n // 8) if scen == 3 else 1
        centers = [rng.randint(60, 1380) for _ in range(k)]
        wins = [_one(rng, scen, centers) for _ in range(n)]
        tries = 0
        while touching_pairs(wins) < 2 and tries < 1000:
            tries += 1
            i, j = rng.sample(range(n), 2)
            f = wins[i][1]
            dur = wins[j][1] - wins[j][0]
            if f + 5 > 1440:
                continue
            dur = min(dur, 1440 - f)
            wins[j][0], wins[j][1] = f, f + dur
        if touching_pairs(wins) < 2:
            continue
        if scen == 3 and overlap_pairs(wins) < n + max(1, n // 10):
            continue
        return [(i + 1, s, f, v) for i, (s, f, v) in enumerate(wins)]
    raise RuntimeError("windows construction failed")
