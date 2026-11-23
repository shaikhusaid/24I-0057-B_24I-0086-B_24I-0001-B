import heapq

# Validation layer: checks a case before the modules use it, and checks every output.
# Each check returns a list of problems; an empty list means OK.

PENALTIES = {0, 1, 2, 4, 6}


def check_case(c):
    p = []
    if c.loc_ids != list(range(c.V)):
        p.append("location ids are not 0..V-1")
    if c.V == 0 or c.types[0] != "D":
        p.append("location 0 (HQ) is missing or not a depot")
    if any(x not in PENALTIES for x in c.penalty):
        p.append("a penalty is not in {0, 1, 2, 4, 6}")
    road_ids = set()
    for r, u, v, m, cab in c.roads:
        if r in road_ids:
            p.append(f"road {r} appears twice")
        road_ids.add(r)
        if not (0 <= u < c.V and 0 <= v < c.V) or u == v:
            p.append(f"road {r} has a bad end ({u}, {v})")
        if m < 1 or cab < 1:
            p.append(f"road {r} has minutes {m} or cable {cab} below 1")
    for i, w in enumerate(c.waves):
        missing = [r for r in w if r not in road_ids]
        if missing:
            p.append(f"wave {i} closes unknown roads {missing[:3]}")
    for t in c.targets:
        if not (isinstance(t, int) and 0 < t < c.V):
            p.append(f"target {t} is not a location other than the HQ")
    if c.capacity < 0:
        p.append(f"capacity {c.capacity} is negative")
    if any(w < 1 or v < 0 for _, _, w, v, _, _ in c.crates):
        p.append("a crate has weight below 1 or a negative value")
    if any(not s < f for _, s, f, _ in c.windows):
        p.append("a window does not start before it finishes")
    if any(not 1 <= pr <= 10 or t < 0 for _, t, pr in c.alarms):
        p.append("an alarm has a priority outside 1..10 or a negative tick")
    return p


def check_route(route, adj, pen, src, dst, blocked):
    p = []
    nodes, roads = route["nodes"], route["roads"]
    if nodes[0] != src or nodes[-1] != dst:
        p.append("route does not run from the source to the destination")
    total = 0
    for u, v, r in zip(nodes, nodes[1:], roads):
        if r in blocked:
            p.append(f"route uses blocked road {r}")
        step = [m for w, m, rr in adj[u] if rr == r and w == v]
        if not step:
            p.append(f"road {r} does not join {u} and {v} on today's map")
            continue
        total += step[0] + pen[v]
    if total != route["cost"]:
        p.append(f"route cost {route['cost']} but its steps add up to {total}")
    return p


def check_load(chosen, weight, value, cap, claimed):
    p = []
    if len(set(chosen)) != len(chosen):
        p.append("a crate is loaded twice")
    if any(c not in weight for c in chosen):
        p.append("an unknown crate is loaded")
        return p
    w = sum(weight[c] for c in chosen)
    if w > cap:
        p.append(f"load weighs {w} kg, capacity is {cap} kg")
    v = sum(value[c] for c in chosen)
    if v != claimed:
        p.append(f"load is worth {v}, the module claims {claimed}")
    return p


def check_windows(chosen, wins, available):
    p = []
    by_id = {w[0]: w for w in wins}
    picked = []
    for wid in chosen:
        if wid not in by_id or wid not in available:
            p.append(f"window {wid} is not available today")
        else:
            picked.append(by_id[wid])
    picked.sort(key=lambda w: (w[1], w[2]))
    for a, b in zip(picked, picked[1:]):
        if b[1] < a[2]:
            p.append(f"windows {a[0]} and {b[0]} overlap")
    return p


def check_cable(tree, roads_by_id, nodes):
    p = []
    if len(tree) != max(len(nodes) - 1, 0):
        p.append(f"{len(tree)} cables for {len(nodes)} locations (need {len(nodes) - 1})")
    parent = {v: v for v in nodes}

    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x
    for r in tree:
        _, u, v, _, _ = roads_by_id[r]
        if u not in parent or v not in parent:
            p.append(f"cable road {r} leaves the reachable part")
            continue
        ru, rv = find(u), find(v)
        if ru == rv:
            p.append(f"cable road {r} closes a cycle")
        parent[ru] = rv
    if nodes and len({find(v) for v in nodes}) != 1:
        p.append("cable layout does not connect every reachable location")
    return p


def check_release(released, alarms):
    p = []
    ids = [a[0] for a in released]
    if sorted(ids) != sorted(a[0] for a in alarms):
        p.append("not every alarm is released exactly once")
    ticks = [r for *_, r in released]
    if any(b <= a for a, b in zip(ticks, ticks[1:])):
        p.append("two alarms are released in the same tick")
    if any(r < t for _, t, _, r in released):
        p.append("an alarm is released before it arrives")
    # replay the arrivals: each released alarm must be the most urgent one waiting
    waiting = []
    arrivals = sorted(released, key=lambda a: (a[1], a[0]))
    i = 0
    for aid, t, pr, r in sorted(released, key=lambda a: a[3]):
        while i < len(arrivals) and arrivals[i][1] <= r:
            bid, bt, bpr, _ = arrivals[i]
            heapq.heappush(waiting, (-bpr, bt, bid))
            i += 1
        top = heapq.heappop(waiting)
        if top != (-pr, t, aid):
            p.append(f"alarm {top[2]} was more urgent than alarm {aid} at tick {r}")
            return p
    return p
