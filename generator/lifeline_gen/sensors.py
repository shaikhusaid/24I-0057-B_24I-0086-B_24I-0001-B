from .common import DRAW, range_tier


# cover chosen first, then only edges touching it are added
def gen(rng, tier):
    for _attempt in range(200):
        n = rng.randint(*DRAW[range_tier(tier)]["sensors"])
        k = rng.randint(max(2, n // 5), n // 2)
        nodes = list(range(n))
        rng.shuffle(nodes)
        C = sorted(nodes[:k])
        R = nodes[k:]
        E = set()
        for r in R:
            for c in rng.sample(C, min(k, rng.randint(1, 3))):
                E.add((min(r, c), max(r, c)))
        for c in C:
            if rng.random() < 0.5 or not any(c in e for e in E):
                d = rng.choice([x for x in C if x != c])
                E.add((min(c, d), max(c, d)))
        possible = [(min(a, b), max(a, b)) for a in C for b in range(n) if a != b]
        rng.shuffle(possible)
        for e in possible:
            if len(E) >= n - 1:
                break
            E.add(e)
        if len(E) < n - 1:
            continue
        return n, k, sorted(E), C
    raise RuntimeError("sensor construction failed")
