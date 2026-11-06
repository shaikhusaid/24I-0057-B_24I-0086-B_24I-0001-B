from . import algos as A


def greedy_fails(c):
    items = [(r[0], r[2], r[3]) for r in c.crates]
    cap = c.info["capacity"]
    return A.greedy_by_ratio(items, cap) < A.knapsack_dp([(w, v) for _, w, v in items], cap)


def route_trap(c, factor_num=1, factor_den=1, strict=True):
    adj = A.adjacency(c.V, c.roads)
    pen = c.pen()
    hop = A.fewest_roads_cost(adj, pen, 0)
    best = A.dijkstra(adj, pen, 0)
    for t in c.targets():
        if strict and factor_num == factor_den:
            if hop[t] > best[t]:
                return True
        elif factor_den * hop[t] >= factor_num * best[t]:
            return True
    return False


def v7(c, E):
    if c.k > 45:
        return
    V, Ec = c.V, c.E
    s = c.scen
    n = len(c.crates)
    cats = [r[1] for r in c.crates]
    waves = c.wave_sets()
    deg = [0] * V
    for _, u, v, _, _ in c.roads:
        deg[u] += 1
        deg[v] += 1

    def need(cond, msg):
        if not cond:
            E.append(("V7", f"study {s}: {msg}"))

    if s == 1:
        need(22 * V <= 20 * Ec <= 32 * V, f"average degree {2 * Ec / V:.2f} not in 2.2..3.2")
        hp = sum(1 for _, _, p in c.locs if p >= 2)
        need(10 * hp >= 4 * V, f"{hp}/{V} locations with penalty >= 2 (< 40%)")
        need(len(waves) >= 3, f"{len(waves)} waves (< 3)")
        k01 = sum(1 for x in cats if x in (0, 1))
        need(100 * k01 >= 55 * n, f"food/water crates {k01}/{n} (< 55%)")
    elif s == 2:
        need(20 * V <= 20 * Ec <= 26 * V, f"average degree {2 * Ec / V:.2f} not in 2.0..2.6")
        k23 = sum(1 for x in cats if x in (2, 3))
        need(100 * k23 >= 45 * n, f"medicine/tool crates {k23}/{n} (< 45%)")
        pr = [a[2] for a in c.alarms]
        need(sum(pr) >= 6 * len(pr), f"mean alarm priority {sum(pr) / len(pr):.2f} (< 6.0)")
    elif s == 3:
        sh = sum(1 for _, t, _ in c.locs if t == "S")
        need(4 * sh >= V, f"{sh}/{V} shelters (< 25%)")
        need(len(waves) >= 3, f"{len(waves)} waves (< 3)")
        ov = A.overlap_pairs(c.windows)
        need(ov >= len(c.windows), f"average overlaps per window {2 * ov / len(c.windows):.2f} (< 2)")
        need(len(set(c.log())) >= 30, f"log uses {len(set(c.log()))} symbols (< 30)")
    elif s == 4:
        need(20 * Ec >= 35 * V, f"average degree {2 * Ec / V:.2f} (< 3.5)")
        if c.tier in ("M", "L"):
            T1 = c.alarms[-1][1] + 1
            need(10 * len(c.alarms) >= 15 * T1, f"alarms per tick {len(c.alarms) / T1:.3f} (< 1.5)")
        k4 = sum(1 for x in cats if x == 4)
        need(10 * k4 >= n, f"rare crates {k4}/{n} (< 10%)")
    elif s == 5:
        need(20 * Ec <= 24 * V, f"average degree {2 * Ec / V:.2f} (> 2.4)")
        need(max(deg) <= 4, f"a location has {max(deg)} roads (> 4)")
        far = max(A.bfs(A.adjacency(V, c.roads), 0))
        need(far >= V // 4, f"farthest location {far} roads from HQ (< floor(V/4) = {V // 4})")
        need(len(waves) >= 3, f"{len(waves)} waves (< 3)")
        closed = frozenset(r for w in waves for r in w)
        d = A.bfs(A.adjacency(V, c.roads, closed), 0)
        need(any(d[t] < 0 for t in c.targets()), "the union of all waves leaves every target reachable")
    elif s == 6:
        k21 = sum(1 for x in cats if x in (2, 1))
        need(100 * k21 >= 55 * n, f"medicine/water crates {k21}/{n} (< 55%)")
        e300 = sum(1 for r in c.crates if r[4] <= 300)
        need(2 * e300 >= n, f"{e300}/{n} crates expire by hour 300 (< half)")
        log = c.log()
        top = max(log.count(ch) for ch in set(log))
        need(4 * top >= len(log), f"most frequent symbol is {100 * top / len(log):.1f}% of the log (< 25%)")


MODULES = {
    "crates": (("crates",), lambda c: len(c.crates)),
    "network": (("locations", "roads", "waves"), lambda c: c.V),
    "radio": (("radio_log", "radio_patterns", "radio_reports"), lambda c: len(c.log())),
    "windows": (("windows",), lambda c: len(c.windows)),
    "incidents": (("incidents",), lambda c: len(c.alarms)),
    "tour": (("sites", "tour"), lambda c: len(c.sites)),
    "pipeline": (("pipeline_dims", "drum_prices"), lambda c: len(c.dims) - 1),
    "sensors": (("sensor_edges", "sensor_cover"), lambda c: c.info["sensor_nodes"]),
    "safety": (("safety_rules", "safety_planted"), lambda c: c.info["safety_vars"]),
    "rations": (("rations",), lambda c: len(c.rations)),
}
ATTR = {"crates": "crates", "locations": "locs", "roads": "roads", "waves": "waves_rows",
        "radio_log": "log_parts", "radio_patterns": "patterns", "radio_reports": "reports",
        "windows": "windows", "incidents": "alarms", "sites": "sites", "tour": "tour",
        "pipeline_dims": "dims", "drum_prices": "drum", "sensor_edges": "sedges",
        "sensor_cover": "cover", "safety_rules": "rules", "safety_planted": "planted",
        "rations": "rations"}


# variety rules 1-4 over all 50 cases
def variety(cases, lines):
    P = []
    S = [c for c in cases if c.tier == "S"]
    g = [c.cid for c in S if _safe(greedy_fails, c)]
    lines.append(f"Rule 1: value/kg greedy not optimal in {len(g)} tier S cases (need 5): {', '.join(g)}")
    if len(g) < 5:
        P.append(("V7", f"rule 1: only {len(g)} tier-S cases where the value/kg greedy is not optimal"))
    r = [c.cid for c in S if _safe(route_trap, c)]
    lines.append(f"Rule 2: fewest-roads route dearer than the cheapest in {len(r)} tier S cases (need 5): {', '.join(r)}")
    if len(r) < 5:
        P.append(("V7", f"rule 2: only {len(r)} tier-S cases with the fewest-roads trap"))
    ML = [c for c in cases if c.tier in ("M", "L")]
    low = mid = high = out = 0
    for c in ML:
        rr, m = len(c.rules), c.info["safety_vars"]
        if not (25 * m <= 10 * rr <= 60 * m):
            out += 1
        if 10 * rr < 35 * m:
            low += 1
        elif 10 * rr <= 48 * m:
            mid += 1
        else:
            high += 1
    lines.append(f"Rule 3: rules per switch in {len(ML)} tier M and L cases: {low} below 3.5 (need 5), "
                 f"{mid} from 3.5 to 4.8 (need 8), {high} above 4.8 (need 5), {out} outside 2.5 to 6.0 (need 0)")
    if len(ML) != 26:
        P.append(("V7", f"rule 3: expected 26 cases of tiers M and L, found {len(ML)}"))
    if out or low < 5 or mid < 8 or high < 5:
        P.append(("V7", "rule 3: rules-per-switch distribution of tiers M and L is not met"))
    dup = []
    for mod, (sheets, size) in MODULES.items():
        seen = {}
        for c in cases:
            try:
                if size(c) < 8:
                    continue
                key = tuple(tuple(getattr(c, ATTR[s])) for s in sheets)
            except Exception:
                continue
            if key in seen:
                dup.append(f"{mod}: {seen[key]} = {c.cid}")
            else:
                seen[key] = c.cid
    lines.append(f"Rule 4: {len(dup)} identical modules of size 8 or more between two cases (need 0)")
    for d in dup:
        P.append(("V7", f"rule 4: equal module {d}"))
    return P


def _safe(f, c):
    try:
        return f(c)
    except Exception:
        return False


def _monotone(seq, cmp):
    nd = all(cmp(seq[j - 1], seq[j]) <= 0 for j in range(1, len(seq)))
    ni = all(cmp(seq[j - 1], seq[j]) >= 0 for j in range(1, len(seq)))
    return nd or ni


def v8(c, E):
    k = c.k
    if k == 46:
        cr = sorted(c.crates)
        num = lambda a, b: (a > b) - (a < b)
        ratio = lambda a, b: num(a[3] * b[2], b[3] * a[2])
        fields = {"value": ([r[3] for r in cr], num), "weight": ([r[2] for r in cr], num),
                  "expiry": ([r[4] for r in cr], num), "serial": ([r[5] for r in cr], num),
                  "value-per-kg": (cr, ratio)}
        mono = [f for f, (seq, cmp) in fields.items() if _monotone(seq, cmp)]
        if not (1500 <= len(cr) <= 3000):
            E.append(("V8", f"trap 46 needs 1,500..3,000 crates, has {len(cr)}"))
        if len(mono) < 3:
            E.append(("V8", f"trap 46: monotone in {mono} only (need >= 3 of 5 fields)"))
    elif k == 47:
        items = [(r[0], r[2], r[3]) for r in c.crates]
        cap = c.info["capacity"]
        g = A.greedy_by_ratio(items, cap)
        opt = A.knapsack_dp([(w, v) for _, w, v in items], cap)
        if not (12 <= len(items) <= 60):
            E.append(("V8", f"trap 47 needs 12..60 crates, has {len(items)}"))
        if 10 * g > 6 * opt:
            E.append(("V8", f"trap 47: greedy reaches {g}/{opt} = {100 * g / opt:.1f}% (> 60%)"))
    elif k == 48:
        V = c.V
        if not (1500 <= V <= 3000):
            E.append(("V8", f"trap 48 needs 1,500..3,000 locations, has {V}"))
        adj = A.adjacency(V, c.roads)
        d0 = A.bfs(adj, 0)
        far = max(range(V), key=lambda v: d0[v])
        diam = max(A.bfs(adj, far))
        # double-sweep BFS is a lower bound, check exactly only if it is short
        if diam < 500:
            diam = max(max(A.bfs(adj, s)) for s in range(V))
        if diam < 500:
            E.append(("V8", f"trap 48: longest distance is {diam} roads (< 500)"))
        if not route_trap(c, 3, 2, strict=False):
            E.append(("V8", "trap 48: no target whose fewest-roads routes all cost >= 1.5 x a cheapest route"))
    elif k == 49:
        log = c.log()
        n = len(log)
        if not (50000 <= n <= 100000):
            E.append(("V8", f"trap 49 needs 50,000..100,000 log symbols, has {n:,}"))
        best = 0
        for p in range(1, 9):
            agree = 0
            for r in range(p):
                col = log[r::p]
                agree += max(col.count(ch) for ch in set(col))
            best = max(best, agree)
        if 10 * best < 9 * n:
            E.append(("V8", f"trap 49: best block of length <= 8 covers {100 * best / n:.1f}% (< 90%)"))
        near = 0
        for _, p, _ in c.patterns:
            m = len(p)
            starts = n - m + 1
            hits = sum(1 for i in A.kmp_positions(log, p[:-1]) if i <= n - m)
            if 2 * hits >= starts:
                near += 1
        if near < 4:
            E.append(("V8", f"trap 49: only {near} patterns whose first (length-1) symbols match at >= half of the start positions"))
