from .campaign import CHECKS

STUDY = {1: "Delta Flood", 2: "Mountain Earthquake", 3: "Coastal Cyclone",
         4: "Urban Flash Flood", 5: "Landslide Corridor", 6: "Outbreak Camp"}


def many(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def pct(a, b):
    return f"{100 * a / b:.1f}%" if b else "n/a"


def campaign_lines(res):
    L = []
    w = L.append
    if res["refused"]:
        w(f"Case {res['case_id']} was refused by the validation layer:")
        for p in res["refused"]:
            w(f"  {p}")
        return L
    w(f"Campaign on case {res['case_id']} (tier {res['tier']}, {STUDY[res['scenario']]})")
    w(f"{res['V']} locations, {res['E']} roads, truck capacity {res['capacity']} kg, "
      f"targets {', '.join(map(str, res['targets']))}")
    w("Checks run every day:")
    for k, text in CHECKS.items():
        w(f"  {k}: {text}")
    for d in res["days"]:
        w("")
        nb = len(d["blocked"])
        blocked = f"{many(nb, 'road')} blocked" if nb else "no roads blocked"
        w(f"Day {d['day']}: {d['event']} ({blocked}, destination {d['destination']})")
        r = d["route"]
        if r is None:
            w(f"  Route: {d['trip']}; {many(d['reachable'], 'location')} reachable from the HQ")
        else:
            w(f"  Route: {d['trip']}, cost {r['cost']} via {many(len(r['roads']), 'road')} out "
              f"(fewest-roads routes: {r['fewest_cost']}); {many(d['reachable'], 'location')} reachable")
        ld = d["load"]
        if ld and ld["stock_before"] == 0:
            w("  Load: none (depot empty, every crate was delivered on earlier days)")
        elif ld:
            w(f"  Load: {ld['crates']} of {ld['stock_before']} crates, {ld['weight']} kg, value {ld['value']} "
              f"(value-per-kg greedy: {ld['greedy_value']}, {pct(ld['greedy_value'], ld['value'])})")
        elif d["day"] == 7:
            w("  Load: none (evacuation day)")
        else:
            w("  Load: none (no trip)")
        wn = d["windows"]
        w(f"  Windows: {wn['staffed']} of {wn['available']} available staffed, value {wn['value']} "
          f"(most valuable first: {wn['baseline_value']}); at most {wn['max_count']} windows possible")
        al = d["alarms"]
        extra = f", extra priority-{al['extra']} alarm at tick 0" if al["extra"] else ""
        w(f"  Alarms: {al['released']} released{extra}; mean wait {al['mean_wait']:.1f} ticks, "
          f"priority 9-10 mean wait {al['urgent_mean_wait']:.1f}, longest wait {al['max_wait']}")
        cb = d["cable"]
        w(f"  Cable: {many(cb['roads'], 'road')} linking {many(cb['locations'], 'location')}, total cost {cb['total']}")
        if d["problems"]:
            w("  Checks FAILED:")
            for p in d["problems"]:
                w(f"    {p}")
        else:
            w(f"  Checks OK: {', '.join(d['checks'])}")
    t = res["total"]
    w("")
    w("Totals over 7 days")
    w(f"  Trips made: {t['trips']} of 7")
    w(f"  Route cost: {t['route_cost']} (fewest-roads routes: {t['fewest_route_cost']})")
    w(f"  Load value: {t['load_value']} (greedy: {t['greedy_load_value']}, {pct(t['greedy_load_value'], t['load_value'])})")
    w(f"  Window value: {t['window_value']} (most valuable first: {t['baseline_window_value']}, "
      f"{pct(t['baseline_window_value'], t['window_value'])})")
    w(f"  Problems found by the checks: {t['problems']}")
    keys = ["route_dijkstra", "route_bellman_ford", "load_dp", "load_greedy", "windows_dp",
            "windows_value_first", "alarms_heap", "alarms_sorted_list", "cable_kruskal", "cable_prim"]
    tot = {k: sum(d["time"].get(k, 0) for d in res["days"]) for k in keys}
    w("  Time over 7 days (s): " + ", ".join(f"{k.replace('_', ' ')} {tot[k]:.3f}" for k in keys))
    return L
