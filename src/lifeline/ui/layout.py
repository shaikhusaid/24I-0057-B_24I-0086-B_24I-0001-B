import math

from ..routes import bfs, build_adj

# Positions for drawing a network (the data has no coordinates).
# Radial tree from the HQ for most maps; a winding band for long corridors.


def layout(V, roads):
    adj = build_adj(V, roads)
    hops, parent = bfs(adj, 0)
    depth = max(hops)
    children = [[] for _ in range(V)]
    order = sorted((h, v) for v, h in enumerate(hops) if h > 0)
    for _, v in order:
        children[parent[v][0]].append(v)
    tree = sorted(parent[v][1] for v in range(1, V) if parent[v])
    if depth > 4 * math.sqrt(V):
        return _serpentine(V, hops, children, depth), tree
    return _radial(V, hops, children, depth), tree


def _leaves(V, children):
    leaves = [1] * V
    stack, seen = [0], []
    while stack:
        u = stack.pop()
        seen.append(u)
        stack.extend(children[u])
    for u in reversed(seen):
        if children[u]:
            leaves[u] = sum(leaves[c] for c in children[u])
    return leaves


def _radial(V, hops, children, depth):
    leaves = _leaves(V, children)
    pos = [(0.5, 0.5)] * V
    span = {0: (0.0, 2 * math.pi)}
    stack = [0]
    while stack:
        u = stack.pop()
        a0, a1 = span[u]
        r = 0.47 * (hops[u] / max(depth, 1)) ** 0.8
        mid = (a0 + a1) / 2
        pos[u] = (0.5 + r * math.cos(mid), 0.5 + r * math.sin(mid))
        total = sum(leaves[c] for c in children[u]) or 1
        a = a0
        for c in children[u]:
            b = a + (a1 - a0) * leaves[c] / total
            span[c] = (a, b)
            stack.append(c)
            a = b
    return [(round(x, 4), round(y, 4)) for x, y in pos]


def _serpentine(V, hops, children, depth):
    # walk the depth along a snake of rows; locations at the same depth sit side by side
    rows = max(3, int(math.sqrt(depth / 3)))
    per_row = math.ceil((depth + 1) / rows)
    by_depth = {}
    for v in range(V):
        by_depth.setdefault(hops[v], []).append(v)
    pos = [(0.5, 0.5)] * V
    for d, vs in by_depth.items():
        row, k = divmod(d, per_row)
        x = (k + 0.5) / per_row
        if row % 2:
            x = 1 - x
        y = (row + 0.5) / rows
        for i, v in enumerate(vs):
            off = (i - (len(vs) - 1) / 2) * 0.12 / rows
            pos[v] = (round(0.03 + 0.94 * x, 4), round(0.05 + 0.9 * y + off, 4))
    return pos
