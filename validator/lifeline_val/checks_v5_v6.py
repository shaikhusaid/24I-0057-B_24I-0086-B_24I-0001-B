from . import algos as A


def v5(c, E):
    log = c.log()
    occ = 0
    for no, p, cnt in sorted(c.patterns):
        true = len(A.kmp_positions(log, p))
        occ += true > 0
        if true != cnt:
            E.append(("V5", f"pattern {no} {p[:12]!r}...: count {cnt} but it occurs {true} times"))
    if occ < 2 or occ > len(c.patterns) - 1:
        E.append(("V5", f"{occ} patterns occur: need at least two that occur and one that does not"))
    parts = [p for p, _ in c.log_parts]
    if parts != sorted(parts):
        E.append(("V5", "log parts are not in order"))
    for (a, b) in c.reports:
        eb = c.info.get("edit_bound")
        d = A.edit_distance(a, b)
        if eb < d:
            E.append(("V5", f"edit_bound {eb} < true edit distance {d}"))
        if eb > len(a) + len(b):
            E.append(("V5", f"edit_bound {eb} > len(a) + len(b) = {len(a) + len(b)}"))
    if c.tier == "S" and c.claims:
        cargo, wcount, wvalue, drum, tour, cover = c.claims[0]
        want = {
            "cargo_opt": (cargo, A.knapsack_dp([(r[2], r[3]) for r in c.crates], c.info["capacity"])),
            "window_count_opt": (wcount, A.max_compatible_count(c.windows)),
            "window_value_opt": (wvalue, A.max_compatible_value(c.windows)),
            "drum_opt": (drum, A.rod_cutting([p for _, p in sorted(c.drum)])),
            "tour_opt": (tour, A.held_karp([(x, y) for _, x, y in sorted(c.sites)])),
            "cover_min": (cover, A.min_vertex_cover_size(c.info["sensor_nodes"], c.sedges)),
        }
        for k, (claimed, true) in want.items():
            if claimed != true:
                E.append(("V5", f"claim {k} = {claimed} but the optimum is {true}"))


def v6(c, E):
    pts = {s: (x, y) for s, x, y in c.sites}
    order = [s for _, s in sorted(c.tour)]
    n = len(pts)
    if order[:1] != [0] or sorted(order) != list(range(n)):
        E.append(("V6", "tour is not a permutation of all sites starting at site 0"))
    else:
        L = sum(A.manhattan(pts[order[j]], pts[order[(j + 1) % n]]) for j in range(n))
        if L != c.info.get("tour_length"):
            E.append(("V6", f"tour_length {c.info.get('tour_length')} but the planted tour measures {L}"))
        if c.tier in ("L", "X"):
            nn = A.nearest_neighbour_length([pts[s] for s in range(n)])
            if L > nn:
                E.append(("V6", f"planted tour {L} longer than the nearest-neighbour tour {nn}"))
    sn, sk = c.info.get("sensor_nodes"), c.info.get("sensor_k")
    C = [x for (x,) in c.cover]
    if len(C) != sk or len(set(C)) != len(C):
        E.append(("V6", f"cover has {len(C)} rows ({len(set(C))} distinct), sensor_k = {sk}"))
    if not (2 <= sk and 2 * sk <= sn):
        E.append(("V6", f"sensor_k {sk} not in 2..n/2 (n = {sn})"))
    Cs = set(C)
    miss = [(u, v) for u, v in c.sedges if u not in Cs and v not in Cs]
    if miss:
        E.append(("V6", f"planted cover misses {len(miss)} edge(s), e.g. {miss[0]}"))
    val = {s: v for s, v in c.planted}
    if any(v not in (0, 1) for v in val.values()):
        E.append(("V6", "planted switch values must be 0 or 1"))
    broken = [no for no, *lits in c.rules
              if not any((l > 0) == (val.get(abs(l)) == 1) for l in lits)]
    if broken:
        E.append(("V6", f"planted assignment breaks {len(broken)} rule(s), e.g. rule {broken[0]}"))
    s = sum(v for _, v, p in c.rations if p == 1)
    if s != c.info.get("rations_target") or s <= 0:
        E.append(("V6", f"planted rations sum to {s}, rations_target is {c.info.get('rations_target')}"))
