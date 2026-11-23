import time

from . import alarms as D
from . import cable as F
from . import inventory as A
from . import routes as B
from . import scheduling as C
from . import validation as V

CHECKS = {
    "route": "route uses only open roads and its cost adds up",
    "load": "load fits the truck and its value adds up",
    "windows": "staffed windows are available and pairwise compatible",
    "alarms": "one alarm per tick, always the most urgent one waiting",
    "cable": "cable connects every reachable location without cycles",
}

DAYS = [
    {"day": 1, "event": "Normal", "wave": None, "dest": 0, "values": {}, "alarm": None},
    {"day": 2, "event": "Storm", "wave": 0, "dest": 1, "values": {3: 2}, "alarm": 9, "slow": True},
    {"day": 3, "event": "Food shortage", "wave": 1, "dest": 2, "values": {0: 2}, "alarm": None},
    {"day": 4, "event": "Dangerous area", "wave": 2, "dest": 0, "values": {}, "alarm": None, "danger": True},
    {"day": 5, "event": "Medical emergency", "wave": 3, "dest": 1, "values": {2: 3}, "alarm": 10},
    {"day": 6, "event": "Flood", "wave": "all", "dest": 2, "values": {}, "alarm": None},
    {"day": 7, "event": "Evacuation", "wave": "all", "dest": 0, "values": {}, "alarm": None, "no_load": True},
]


def _timed(fn, *args):
    t0 = time.perf_counter()
    out = fn(*args)
    return out, time.perf_counter() - t0


def world_of(case, d):
    nw = len(case.waves)
    if d["wave"] is None or nw == 0:
        blocked = set()
    elif d["wave"] == "all":
        blocked = {r for w in case.waves for r in w}
    else:
        blocked = set(case.waves[d["wave"] % nw])
    minutes = {r: m for r, u, v, m, c in case.roads}
    if d.get("slow"):
        minutes = {r: (3 * m + 1) // 2 for r, m in minutes.items()}   # x1.5 rounded up
    pen = [p * 2 if p >= 2 else p for p in case.penalty] if d.get("danger") else list(case.penalty)
    return blocked, minutes, pen


def run_day(case, d, stock):
    day = {"day": d["day"], "event": d["event"], "checks": [], "problems": []}
    blocked, minutes, pen = world_of(case, d)
    dest = case.targets[d["dest"]]
    adj = B.build_adj(case.V, case.roads, blocked, minutes)
    day["blocked"] = sorted(blocked)
    day["destination"] = dest

    # B: route (primary Dijkstra, baseline Bellman-Ford, rule of thumb fewest roads)
    out, t_dij = _timed(B.plan_route, adj, pen, 0, dest, "dijkstra")
    _, t_bf = _timed(B.bellman_ford, adj, pen, 0)
    day["reachable"] = len(out["reachable"])
    day["route"] = None
    if out["cost"] is None:
        day["trip"] = "skipped: destination not reachable on today's map"
    else:
        back = None
        if not d.get("no_load"):
            back = B.plan_route(adj, pen, dest, 0)
        cost = out["cost"] + (back["cost"] if back else 0)
        fewest = out["fewest_cost"] + (back["fewest_cost"] if back else 0)
        day["trip"] = "one-way" if back is None else "round trip"
        day["route"] = {"nodes": out["nodes"], "roads": out["roads"], "cost": cost,
                        "back_nodes": back["nodes"] if back else None,
                        "fewest_nodes": out["fewest_nodes"], "fewest_cost": fewest}
        for r in (out, back):
            if r:
                probs = V.check_route(r, adj, pen, r["nodes"][0], r["nodes"][-1], blocked)
                day["problems"] += probs
        day["checks"].append("route")
    day["time"] = {"route_dijkstra": t_dij, "route_bellman_ford": t_bf}

    # A: loading, only if the trip is made and not on Day 7
    day["load"] = None
    if day["route"] and not d.get("no_load"):
        mult = d["values"]
        items = [(cid, w, (v * mult.get(cat, 1))) for cid, cat, w, v, e, s in stock]
        (best, chosen), t_dp = _timed(A.dp_knapsack, items, case.capacity)
        (gval, gchosen), t_g = _timed(A.greedy_ratio, items, case.capacity)
        weight = {i[0]: i[1] for i in items}
        value = {i[0]: i[2] for i in items}
        day["problems"] += V.check_load(chosen, weight, value, case.capacity, best)
        day["problems"] += V.check_load(gchosen, weight, value, case.capacity, gval)
        day["checks"].append("load")
        day["load"] = {"value": best, "crates": len(chosen), "weight": sum(weight[c] for c in chosen),
                       "greedy_value": gval, "chosen": chosen, "stock_before": len(stock)}
        day["time"].update(load_dp=t_dp, load_greedy=t_g)
        taken = set(chosen)
        stock[:] = [s for s in stock if s[0] not in taken]

    # C: windows; window_id + day divisible by 5 are unavailable
    wins = [w for w in case.windows if (w[0] + d["day"]) % 5 != 0]
    (wv, wch), t_v = _timed(C.max_value, wins)
    (bv, bch), t_bv = _timed(C.value_first, wins)
    cnt, _ = C.max_count(wins)
    avail = {w[0] for w in wins}
    day["problems"] += V.check_windows(wch, wins, avail) + V.check_windows(bch, wins, avail)
    day["checks"].append("windows")
    day["windows"] = {"available": len(wins), "value": wv, "staffed": len(wch), "chosen": wch,
                      "baseline_value": bv, "baseline_chosen": bch, "max_count": cnt}
    day["time"].update(windows_dp=t_v, windows_value_first=t_bv)

    # D: alarms, plus the extra alarm of the day at tick 0
    stream = list(case.alarms)
    if d["alarm"]:
        stream.append((max((a[0] for a in stream), default=0) + 1, 0, d["alarm"]))
    rel, t_h = _timed(D.release_heap, stream)
    rel2, t_l = _timed(D.release_sorted_list, stream)
    day["problems"] += V.check_release(rel, stream)
    if rel != rel2:
        day["problems"].append("heap and sorted-list release orders differ")
    day["checks"].append("alarms")
    day["alarms"] = dict(D.wait_stats(rel), extra=d["alarm"], curve=D.queue_curve(rel))
    day["time"].update(alarms_heap=t_h, alarms_sorted_list=t_l)

    # F: cable over the part of today's map reachable from the HQ
    (ct, tree, nodes), t_k = _timed(F.kruskal, adj, case.roads)
    (pt, _, _), t_p = _timed(F.prim_array, adj, case.roads)
    by_id = {r[0]: r for r in case.roads}
    day["problems"] += V.check_cable(tree, by_id, nodes)
    if pt != ct:
        day["problems"].append(f"Kruskal total {ct} differs from Prim total {pt}")
    day["checks"].append("cable")
    day["cable"] = {"total": ct, "roads": len(tree), "locations": len(nodes)}
    day["time"].update(cable_kruskal=t_k, cable_prim=t_p)
    return day


def run_campaign(case):
    problems = V.check_case(case)
    if problems:
        return {"case_id": case.case_id, "refused": problems, "days": []}
    stock = list(case.crates)
    days = [run_day(case, d, stock) for d in DAYS]
    total = {
        "trips": sum(1 for d in days if d["route"]),
        "route_cost": sum(d["route"]["cost"] for d in days if d["route"]),
        "fewest_route_cost": sum(d["route"]["fewest_cost"] for d in days if d["route"]),
        "load_value": sum(d["load"]["value"] for d in days if d["load"]),
        "greedy_load_value": sum(d["load"]["greedy_value"] for d in days if d["load"]),
        "window_value": sum(d["windows"]["value"] for d in days),
        "baseline_window_value": sum(d["windows"]["baseline_value"] for d in days),
        "problems": sum(len(d["problems"]) for d in days),
    }
    return {"case_id": case.case_id, "tier": case.tier, "scenario": case.scenario, "V": case.V,
            "E": case.E, "capacity": case.capacity, "targets": case.targets, "refused": [],
            "days": days, "total": total}
