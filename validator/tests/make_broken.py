import argparse
import json
import os
import sys

from openpyxl import Workbook, load_workbook

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from lifeline_val.spec import SHEETS
from lifeline_val.algos import adjacency, bfs

BASES = {"A": 6, "B": 22, "C": 47}
H = dict(SHEETS)


def read(path):
    wb = load_workbook(path, read_only=True)
    data = {}
    for name, _ in SHEETS:
        it = wb[name].iter_rows(values_only=True)
        next(it)
        data[name] = [list(r) for r in it]
    return data


def subset(data, cid):
    return {n: [list(r) for r in rows if r[0] == cid] for n, rows in data.items()}


def write(d, path, extra_sheet=False, header_patch=None):
    wb = Workbook(write_only=True)
    for name, header in SHEETS:
        ws = wb.create_sheet(name)
        h = list(header)
        if header_patch and header_patch[0] == name:
            h[header_patch[1]] = header_patch[2]
        ws.append(h)
        for r in d[name]:
            ws.append(r)
    if extra_sheet:
        ws = wb.create_sheet("notes")
        ws.append(["remark"])
        ws.append(["hand-written note"])
    wb.save(path)


def col(sheet, name):
    return H[sheet].index(name)


def case_row(d):
    return d["cases"][0]


def cv(d, name):
    return case_row(d)[col("cases", name)]


def set_cv(d, name, value):
    case_row(d)[col("cases", name)] = value


def a_extra_sheet(d):
    return dict(extra_sheet=True)


def a_weight(d):
    d["crates"][2][col("crates", "weight")] = 25


def a_bad_road(d):
    V = len(d["locations"])
    d["roads"][0][col("roads", "v")] = V


def a_waves_overlap(d):
    w0 = [r for r in d["waves"] if r[1] == 0][0][2]
    d["waves"].append([d["waves"][0][0], 1, w0])
    d["waves"].sort(key=lambda r: (r[1], r[2]))


def a_claim(d):
    d["claims"][0][col("claims", "cargo_opt")] += 5


def a_tour_len(d):
    set_cv(d, "tour_length", cv(d, "tour_length") + 1)


def a_delta_penalties(d):
    for r in d["locations"]:
        if r[col("locations", "loc_id")] != 0:
            r[col("locations", "penalty")] = 1


def a_tier(d):
    set_cv(d, "tier", "M")


def b_header(d):
    return dict(header_patch=("windows", 1, "window"))


def b_duration(d):
    r = d["windows"][4]
    r[col("windows", "start")] = 100
    r[col("windows", "finish")] = 700


def b_alarm_id(d):
    d["incidents"][5][col("incidents", "alarm_id")] = d["incidents"][4][col("incidents", "alarm_id")]


def b_disconnect(d):
    V = len(d["locations"])
    roads = d["roads"]
    deg = [0] * V
    for r in roads:
        deg[r[2]] += 1
        deg[r[3]] += 1
    have = {(r[2], r[3]) for r in roads}
    leaf = next(v for v in range(1, V) if deg[v] == 1)
    r = next(r for r in roads if leaf in (r[2], r[3]))
    for a in range(1, V):
        for b in range(a + 1, V):
            if leaf not in (a, b) and (a, b) not in have and deg[a] < 3 and deg[b] < 3:
                r[2], r[3] = a, b
                return


def b_edit_bound(d):
    set_cv(d, "edit_bound", cv(d, "edit_bound") - 1)


def b_planted(d):
    m = cv(d, "safety_vars")
    val = {r[1]: r[2] for r in d["safety_planted"]}
    for s in range(1, m + 1):
        flipped = dict(val)
        flipped[s] = 1 - val[s]
        if any(not any((l > 0) == (flipped[abs(l)] == 1) for l in r[2:5]) for r in d["safety_rules"]):
            d["safety_planted"][s - 1][2] = flipped[s]
            return


def b_corridor_degree(d):
    V = len(d["locations"])
    roads = d["roads"]
    have = {(r[2], r[3]) for r in roads}
    hub = 1
    added = 0
    for x in range(2, V):
        p = (min(hub, x), max(hub, x))
        if p not in have:
            roads.append([roads[0][0], len(roads), p[0], p[1], 30, 30])
            have.add(p)
            added += 1
        if added == 5:
            break


def b_rate(d):
    for r in d["incidents"]:
        r[col("incidents", "tick")] //= 2


def c_greedy_ok(d):
    total = sum(r[col("crates", "weight")] for r in d["crates"])
    set_cv(d, "capacity", (6 * total) // 10)


def c_rations(d):
    r = next(r for r in d["rations"] if r[col("rations", "planted")] == 0)
    r[col("rations", "planted")] = 1


def c_target_hq(d):
    set_cv(d, "target_1", 0)


def c_serial(d):
    d["crates"][0][col("crates", "serial")] = 1234567


def c_pattern_count(d):
    d["radio_patterns"][1][col("radio_patterns", "count")] += 1


# one defect per copy and the check that must catch it
DEFECTS = {
    "A": [("extra_sheet", "V1", "an extra sheet 'notes' is added to the workbook", a_extra_sheet),
          ("tier", "V1", "tier of case 06 written as 'M' instead of 'S'", a_tier),
          ("crate_weight", "V2", "crate 3 weighs 25 kg (range 1..20)", a_weight),
          ("road_end", "V3", "road 0 ends at location V, which does not exist", a_bad_road),
          ("waves_overlap", "V4", "a road of wave 0 is also put into wave 1", a_waves_overlap),
          ("claim_cargo", "V5", "claims.cargo_opt raised by 5 above the true optimum", a_claim),
          ("tour_length", "V6", "tour_length is 1 more than the planted tour measures", a_tour_len),
          ("delta_penalty", "V7", "every penalty set to 1, so < 40% of locations have penalty >= 2", a_delta_penalties)],
    "B": [("header", "V1", "header of sheet windows says 'window' instead of 'window_id'", b_header),
          ("window_duration", "V2", "window 5 lasts 600 minutes (range 5..480)", b_duration),
          ("alarm_id", "V3", "alarm 6 repeats the id of alarm 5", b_alarm_id),
          ("disconnected", "V4", "the only road of a leaf location is moved elsewhere, isolating it", b_disconnect),
          ("edit_bound", "V5", "edit_bound is 1 below the true edit distance", b_edit_bound),
          ("planted_safety", "V6", "one planted switch flipped so that a safety rule is broken", b_planted),
          ("corridor_degree", "V7", "five roads added to location 1: more than 4 roads at one location", b_corridor_degree),
          ("alarm_rate", "V2", "all alarm ticks halved: more than 1.8 alarms per tick", b_rate)],
    "C": [("greedy_fits", "V8", "capacity raised to 60% of the weight: the value/kg greedy is no longer <= 60% of optimal", c_greedy_ok),
          ("rations_sum", "V6", "an extra ration item marked planted: planted sum != rations_target", c_rations),
          ("target_is_hq", "V3", "target_1 set to 0, the HQ", c_target_hq),
          ("serial_7_digits", "V2", "serial of crate 1 has 7 digits", c_serial),
          ("pattern_count", "V5", "the count of pattern 1 is increased by one", c_pattern_count)],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default="cases.xlsx")
    a = ap.parse_args()
    data = read(a.cases)
    seed = data["cases"][0][1]
    manifest = []
    for tag, k in BASES.items():
        cid = f"{seed}-{k:02d}"
        base = subset(data, cid)
        name = f"valid_{tag}_case{k:02d}.xlsx"
        write(base, os.path.join(HERE, name))
        manifest.append(dict(file=name, case=cid, expect="PASS", rule="", defect="unchanged copy of a valid case"))
        for i, (slug, rule, text, fn) in enumerate(DEFECTS[tag], 1):
            d = {n: [list(r) for r in rows] for n, rows in base.items()}
            opts = fn(d) or {}
            bname = f"broken_{tag}{i}_{slug}.xlsx"
            write(d, os.path.join(HERE, bname), **opts)
            manifest.append(dict(file=bname, case=cid, expect="FAIL", rule=rule, defect=text))
    with open(os.path.join(HERE, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    nv = sum(1 for m in manifest if m["expect"] == "PASS")
    print(f"Wrote {nv} valid and {len(manifest) - nv} broken copies to validator/tests")


if __name__ == "__main__":
    main()
