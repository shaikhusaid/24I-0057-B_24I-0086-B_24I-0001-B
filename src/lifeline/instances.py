import random

# Experiment inputs built as in Section 4.3 of the project statement.
POOL_START = "1-44"     # first case of our tier L sample (seed 4); pools take consecutive master cases


def _consecutive(store, start=POOL_START):
    ids = store.case_ids()
    i = ids.index(start)
    return ids[i:] + ids[:i]


# crates appended and renumbered from 1
def crate_pool(store, n):
    out = []
    for cid in _consecutive(store):
        for _, cat, w, v, e, s in store.load(cid).crates:
            out.append((len(out) + 1, w, v))
            if len(out) == n:
                return out
    raise ValueError(f"the master dataset has fewer than {n} crates")


# windows of the i-th case shifted by 1440 * i minutes
def window_pool(store, n):
    out = []
    for i, cid in enumerate(_consecutive(store)):
        for _, s, f, v in store.load(cid).windows:
            out.append((len(out) + 1, s + 1440 * i, f + 1440 * i, v))
            if len(out) == n:
                return out
    raise ValueError(f"the master dataset has fewer than {n} windows")


# alarm ticks shifted past the last tick of the previous case
def alarm_pool(store, m):
    out, offset = [], 0
    for cid in _consecutive(store):
        alarms = store.load(cid).alarms
        last = offset
        for _, t, p in alarms:
            out.append((len(out) + 1, t + offset, p))
            last = max(last, t + offset)
            if len(out) == m:
                return out
        offset = last + 1
    raise ValueError(f"the master dataset has fewer than {m} alarms")


# the master case whose network size is closest to V (ties: earlier in master order)
def master_network(store, V):
    best = None
    sizes = dict(store.con.execute("SELECT case_id, COUNT(*) FROM locations GROUP BY case_id"))
    for cid in store.case_ids():
        n = sizes[cid]
        if best is None or abs(n - V) < abs(best[0] - V):
            best = (n, cid)
    c = store.load(best[1])
    return c.case_id, c.V, c.roads, c.penalty


# synthetic connected graph from seed s: random spanning tree plus extra roads,
# minutes uniform 1..60, penalties from {0, 1, 2, 4, 6}
def synthetic_network(V, extra_ratio, seed, corridor=False):
    rng = random.Random(f"{seed}-{V}-{extra_ratio}-{corridor}")
    pairs = set()
    for v in range(1, V):
        u = v - 1 if corridor else rng.randrange(v)
        pairs.add((u, v))
    target = V - 1 + int(extra_ratio * V)
    while len(pairs) < target:
        if corridor:
            u = rng.randrange(V - 2)
            pairs.add((u, u + 2))       # a short bypass, the corridor stays long
        else:
            u, v = sorted(rng.sample(range(V), 2))
            pairs.add((u, v))
    if corridor:
        # shuffle the ids (HQ stays 0), as the groups did, so road order does not follow the corridor
        rest = list(range(1, V))
        rng.shuffle(rest)
        new = [0] + rest
        pairs = {tuple(sorted((new[u], new[v]))) for u, v in pairs}
    roads = [(k, u, v, rng.randint(1, 60), rng.randint(1, 100)) for k, (u, v) in enumerate(sorted(pairs))]
    pen = [0] + [rng.choice((0, 1, 2, 4, 6)) for _ in range(V - 1)]
    return roads, pen
