import argparse
import bisect
import json
import os
import sys
from collections import Counter

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "validator"))
from lifeline_val.loader import load, group_by_case
from lifeline_val.case import Case
from lifeline_val import algos as A

STUDY = {1: "Delta", 2: "Quake", 3: "Cyclone", 4: "Urban", 5: "Landslide", 6: "Outbreak"}


def knap_np(w, v, cap):
    f = np.zeros(cap + 1, dtype=np.int64)
    for wi, vi in zip(w, v):
        if wi <= cap:
            f[wi:] = np.maximum(f[wi:], f[:-wi] + vi if wi else f + vi)
    return int(f[cap])


def greedy_value_windows(wins):
    chosen_s, chosen_f, tot = [], [], 0
    for wid, s, f, v in sorted(wins, key=lambda x: (-x[3], x[0])):
        i = bisect.bisect_right(chosen_s, s)
        ok = (i == 0 or chosen_f[i - 1] <= s) and (i == len(chosen_s) or chosen_s[i] >= f)
        if ok:
            chosen_s.insert(i, s)
            chosen_f.insert(i, f)
            tot += v
    return tot


def max_concurrent(wins):
    ev = []
    for _, s, f, _ in wins:
        ev += [(s, 1), (f, -1)]
    ev.sort(key=lambda e: (e[0], e[1]))
    cur = best = 0
    for _, d in ev:
        cur += d
        best = max(best, cur)
    return best


def backlog(alarms):
    by = Counter(t for _, t, _ in alarms)
    q = peak = t = 0
    last = alarms[-1][1]
    while t <= last or q:
        q += by.get(t, 0)
        if q:
            q -= 1
        peak = max(peak, q)
        t += 1
    return peak, t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default="cases.xlsx")
    ap.add_argument("--out", default=os.path.join(HERE, "data_profile.json"))
    a = ap.parse_args()
    wb = load(a.cases)
    g = group_by_case(wb)
    cases = [Case(cid, g[cid]) for cid in [r[0] for r in wb.rows["cases"]]]
    rows = []
    for c in cases:
        n = len(c.crates)
        W = c.info["capacity"]
        w = [r[2] for r in c.crates]
        v = [r[3] for r in c.crates]
        opt = knap_np(w, v, W)
        gr = A.greedy_by_ratio([(r[0], r[2], r[3]) for r in c.crates], W)
        adj = A.adjacency(c.V, c.roads)
        pen = c.pen()
        hop = A.fewest_roads_cost(adj, pen, 0)
        best = A.dijkstra(adj, pen, 0)
        ratios = [hop[t] / best[t] for t in c.targets()]
        waves = c.wave_sets()
        closed = frozenset(r for wv in waves for r in wv)
        reach = sum(1 for d in A.bfs(A.adjacency(c.V, c.roads, closed), 0) if d >= 0)
        lost_t = sum(1 for t in c.targets() if A.bfs(A.adjacency(c.V, c.roads, closed), 0)[t] < 0)
        tg = c.targets()
        days = 0
        for d, t in zip(range(1, 8), [tg[0], tg[1], tg[2], tg[0], tg[1], tg[2], tg[0]]):
            blk = frozenset() if d == 1 else frozenset(waves[(d - 2) % len(waves)]) if d <= 5 else closed
            days += A.bfs(A.adjacency(c.V, c.roads, blk), 0)[t] >= 0
        deg = Counter()
        for _, u, x, _, _ in c.roads:
            deg[u] += 1
            deg[x] += 1
        wopt = A.max_compatible_value(c.windows)
        wgr = greedy_value_windows(c.windows)
        ov = A.overlap_pairs(c.windows)
        pk, drain = backlog(c.alarms)
        log = c.log()
        freq = Counter(log)
        cables = [r[4] for r in c.roads]
        rows.append(dict(
            cid=c.cid, tier=c.tier, study=STUDY[c.scen], n=n, W=W, nW=n * W,
            greedy_pct=100 * gr / opt, cat_ties=n - len({(x, y) for x, y in zip(w, v)}),
            V=c.V, E=c.E, avgdeg=2 * c.E / c.V, maxdeg=max(deg.values()),
            hop_ratio=max(ratios), waves=len(waves), closed=len(closed),
            reach_after=reach, lost_targets=lost_t, trip_days=days, distinct_cable=len(set(cables)),
            win=len(c.windows), avg_ov=2 * ov / len(c.windows), conc=max_concurrent(c.windows),
            wgreedy_pct=100 * wgr / wopt,
            alarms=len(c.alarms), rate=len(c.alarms) / (c.alarms[-1][1] + 1),
            backlog=pk, drain=drain, mean_prio=sum(x[2] for x in c.alarms) / len(c.alarms),
            log=len(log), symbols=len(freq), top_sym=100 * max(freq.values()) / len(log),
            sites=len(c.sites), stages=len(c.dims) - 1, drum=len(c.drum),
            sens=c.info["sensor_nodes"], k=c.info["sensor_k"],
            ratio=len(c.rules) / c.info["safety_vars"], rations=len(c.rations),
            target=c.info["rations_target"]))
    traps = {}
    for c in cases:
        if c.k == 46:
            traps["46"] = dict(n=len(c.crates), distinct_values=len({r[3] for r in c.crates}),
                               distinct_weights=len({r[2] for r in c.crates}))
        if c.k == 47:
            items = [(r[0], r[2], r[3]) for r in c.crates]
            traps["47"] = dict(n=len(items), W=c.info["capacity"],
                               greedy=A.greedy_by_ratio(items, c.info["capacity"]),
                               opt=knap_np([r[2] for r in c.crates], [r[3] for r in c.crates], c.info["capacity"]))
        if c.k == 48:
            adj = A.adjacency(c.V, c.roads)
            d0 = A.bfs(adj, 0)
            far = max(range(c.V), key=lambda v: d0[v])
            pen = c.pen()
            hop = A.fewest_roads_cost(adj, pen, 0)
            best = A.dijkstra(adj, pen, 0)
            t = max(c.targets(), key=lambda t: hop[t] / best[t])
            traps["48"] = dict(V=c.V, E=c.E, diam_lb=max(A.bfs(adj, far)), ecc_hq=max(d0),
                               hop_cost=hop[t], best_cost=best[t], hop_roads=d0[t])
        if c.k == 49:
            log = c.log()
            n = len(log)
            fr = []
            for _, p_, cnt in sorted(c.patterns):
                m = len(p_)
                hits = sum(1 for i in A.kmp_positions(log, p_[:-1]) if i <= n - m)
                fr.append(round(100 * hits / (n - m + 1), 1))
            traps["49"] = dict(n=n, top=round(100 * log.count("A") / n, 1), prefix_pct=fr,
                               counts=[cnt for _, _, cnt in sorted(c.patterns)])
    with open(a.out, "w") as f:
        json.dump(dict(rows=rows, traps=traps), f, indent=0)

    keys = [("n", "crates"), ("W", "truck capacity"), ("greedy_pct", "value/kg greedy, % of best load"),
            ("V", "locations"), ("E", "roads"), ("hop_ratio", "fewest-roads route cost / cheapest"),
            ("win", "rescue windows"), ("wgreedy_pct", "highest-value-first windows, % of best"),
            ("alarms", "alarms"), ("backlog", "most alarms waiting at once"), ("log", "radio log symbols"),
            ("sites", "relief sites"), ("drum", "drum length")]
    print("Smallest to largest value per tier (S / M / L / X):")
    for k, label in keys:
        parts = []
        for t in ("S", "M", "L", "X"):
            vals = [r[k] for r in rows if r["tier"] == t]
            f = (lambda x: f"{x:,.1f}") if isinstance(vals[0], float) else (lambda x: f"{x:,}")
            parts.append(f"{f(min(vals))}-{f(max(vals))}")
        print(f"{label}: {' / '.join(parts)}")
    print(f"Trap 47: greedy loads {traps['47']['greedy']} of the best {traps['47']['opt']}")
    print(f"Trap 48: fewest-roads route costs {traps['48']['hop_cost']}, cheapest {traps['48']['best_cost']}")
    print(f"Wrote {os.path.relpath(a.out)}")

if __name__ == "__main__":
    main()
