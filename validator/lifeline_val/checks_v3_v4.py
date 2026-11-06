from .algos import adjacency, bfs
from .checks_v1_v2 import _consecutive


def v3(c, E):
    i = c.info
    _consecutive(E, "crate_id", [r[0] for r in c.crates], 1)
    if len({r[5] for r in c.crates}) != len(c.crates):
        E.append(("V3", "crate serials are not distinct"))
    _consecutive(E, "loc_id", [r[0] for r in c.locs], 0)
    V = c.V
    if c.locs and (c.locs[0][0] != 0 or c.locs[0][1] != "D" or c.locs[0][2] != 0):
        E.append(("V3", "location 0 (HQ) must be type D with penalty 0"))
    tys = {r[1] for r in c.locs}
    if "S" not in tys or "H" not in tys:
        E.append(("V3", "need at least one shelter (S) and one hospital (H)"))
    _consecutive(E, "road_no", [r[0] for r in c.roads], 0)
    seen = set()
    for no, u, v, m, cb in c.roads:
        if not (0 <= u < V and 0 <= v < V):
            E.append(("V3", f"road {no} ({u}, {v}) refers to a location that does not exist"))
        elif not u < v:
            E.append(("V3", f"road {no} has u = {u} not < v = {v}"))
        if (u, v) in seen:
            E.append(("V3", f"road pair ({u}, {v}) repeated"))
        seen.add((u, v))
    t = c.targets()
    types = c.types()
    if len(set(t)) != 3:
        E.append(("V3", f"targets {t} are not distinct"))
    for x in t:
        if not (isinstance(x, int) and 0 < x < V) or types[x] not in ("S", "H"):
            E.append(("V3", f"target {x} is not an existing shelter/hospital other than the HQ"))
    _consecutive(E, "wave_no", sorted({w for w, _ in c.waves_rows}), 0)
    for w, r in c.waves_rows:
        if not (0 <= r < c.E):
            E.append(("V3", f"wave {w} refers to road {r} that does not exist"))
    _consecutive(E, "radio_log part", [p for p, _ in c.log_parts], 1)
    _consecutive(E, "pattern_no", [p[0] for p in c.patterns], 0)
    _consecutive(E, "window_id", [w[0] for w in c.windows], 1)
    _consecutive(E, "alarm_id", [a[0] for a in c.alarms], 1)
    _consecutive(E, "site_no", [s[0] for s in c.sites], 0)
    _consecutive(E, "tour step", [s[0] for s in c.tour], 0)
    ns = len(c.sites)
    for step, s in c.tour:
        if not (0 <= s < ns):
            E.append(("V3", f"tour step {step} refers to site {s} that does not exist"))
    _consecutive(E, "pipeline idx", [d[0] for d in c.dims], 0)
    _consecutive(E, "drum length", [d[0] for d in c.drum], 1)
    sn = i.get("sensor_nodes")
    se = set()
    for u, v in c.sedges:
        if not (0 <= u < v < sn):
            E.append(("V3", f"sensor edge ({u}, {v}) invalid (loop, u >= v or unknown node)"))
        if (u, v) in se:
            E.append(("V3", f"sensor edge ({u}, {v}) repeated"))
        se.add((u, v))
    for (x,) in c.cover:
        if not (0 <= x < sn):
            E.append(("V3", f"cover node {x} does not exist"))
    _consecutive(E, "rule_no", [r[0] for r in c.rules], 1)
    m = i.get("safety_vars")
    for no, *lits in c.rules:
        if any(l == 0 or abs(l) > m for l in lits) or len({abs(l) for l in lits}) != 3:
            E.append(("V3", f"rule {no} {lits}: literals must be non-zero, on 3 different switches 1..{m}"))
    _consecutive(E, "safety switch", [p[0] for p in c.planted], 1)
    if len(c.planted) != m:
        E.append(("V3", f"{len(c.planted)} planted switches != safety_vars {m}"))
    _consecutive(E, "ration item", [x[0] for x in c.rations], 0)


def v4(c, E):
    V = c.V
    adj = adjacency(V, c.roads)
    d = bfs(adj, 0)
    unreached = sum(1 for x in d if x < 0)
    if unreached:
        E.append(("V4", f"network not connected before closures ({unreached} locations unreachable from HQ)"))
    waves = c.wave_sets()
    cap = max(1, c.E // 4)
    allr = [r for w in waves for r in w]
    if len(allr) != len(set(allr)):
        E.append(("V4", "waves are not disjoint (a road is closed twice)"))
    for no, w in enumerate(waves):
        if not (1 <= len(w) <= cap):
            E.append(("V4", f"wave {no} closes {len(w)} roads (allowed 1..{cap})"))
