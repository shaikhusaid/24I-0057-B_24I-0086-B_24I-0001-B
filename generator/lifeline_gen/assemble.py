from . import crates, network, radio, windows, incidents, tour, pipeline
from . import sensors, safety, rations, claims
from .common import tier_of, scenario_of, case_id, rng_for

SHEETS = [
    ("cases", ["case_id", "group_seed", "case_no", "tier", "scenario", "capacity",
               "target_0", "target_1", "target_2", "edit_bound", "tour_length",
               "sensor_nodes", "sensor_k", "safety_vars", "rations_target"]),
    ("crates", ["case_id", "crate_id", "cat", "weight", "value", "expiry", "serial"]),
    ("locations", ["case_id", "loc_id", "type", "penalty"]),
    ("roads", ["case_id", "road_no", "u", "v", "minutes", "cable"]),
    ("waves", ["case_id", "wave_no", "road_no"]),
    ("radio_log", ["case_id", "part", "text"]),
    ("radio_patterns", ["case_id", "pattern_no", "pattern", "count"]),
    ("radio_reports", ["case_id", "report_a", "report_b"]),
    ("windows", ["case_id", "window_id", "start", "finish", "value"]),
    ("incidents", ["case_id", "alarm_id", "tick", "priority"]),
    ("sites", ["case_id", "site_no", "x", "y"]),
    ("tour", ["case_id", "step", "site_no"]),
    ("pipeline_dims", ["case_id", "idx", "dim"]),
    ("drum_prices", ["case_id", "length", "price"]),
    ("sensor_edges", ["case_id", "u", "v"]),
    ("sensor_cover", ["case_id", "node"]),
    ("safety_rules", ["case_id", "rule_no", "lit_1", "lit_2", "lit_3"]),
    ("safety_planted", ["case_id", "switch", "value"]),
    ("rations", ["case_id", "item", "value", "planted"]),
    ("claims", ["case_id", "cargo_opt", "window_count_opt", "window_value_opt",
                "drum_opt", "tour_opt", "cover_min"]),
]

# variety rules 1 and 2 are planted on chosen tier S cases
def greedy_fails_planted(k):
    return tier_of(k) == "S" and k % 2 == 1


def route_trap_planted(k):
    return tier_of(k) == "S" and k % 2 == 0 and scenario_of(k) != 5


def build_case(seed, k):
    tier, scen, cid = tier_of(k), scenario_of(k), case_id(seed, k)
    signature = k <= 45
    out = {name: [] for name, _ in SHEETS}

    r = rng_for(seed, k, "crates")
    if k == 46:
        crate_rows, cap = crates.gen_dock_order_trap(r)
    elif k == 47:
        crate_rows, cap = crates.gen_best_looking_trap(r)
    else:
        crate_rows, cap = crates.gen_regular(r, scen, tier, greedy_fails_planted(k))
    out["crates"] = crate_rows

    r = rng_for(seed, k, "network")
    if k == 48:
        net = network.build_trap48(r)
    else:
        net = network.build(r, scen, tier, signature=signature,
                            force_route_trap=route_trap_planted(k))
    out["locations"] = [(v, net.types[v], net.pen[v]) for v in range(net.V)]
    out["roads"] = [(i, u, v, net.minutes[i], net.cable[i])
                    for i, (u, v) in enumerate(net.edges)]
    out["waves"] = [(w, r_) for w, roads in enumerate(net.waves) for r_ in roads]

    r = rng_for(seed, k, "radio")
    log = radio.gen_log(r, scen, tier, trap49=(k == 49))
    out["radio_log"] = [(i + 1, p) for i, p in enumerate(radio.split_parts(r, log))]
    pats = radio.gen_patterns(r, log, trap49=(k == 49))
    out["radio_patterns"] = [(i, p, c) for i, (p, c) in enumerate(pats)]
    rep_a, rep_b, edit_bound = radio.gen_reports(r, scen, tier)
    out["radio_reports"] = [(rep_a, rep_b)]

    out["windows"] = windows.gen(rng_for(seed, k, "windows"), scen, tier)
    out["incidents"] = incidents.gen(rng_for(seed, k, "incidents"), scen, tier)

    r = rng_for(seed, k, "tour")
    pts = tour.gen_sites(r, tier)
    t, tlen = tour.planted_tour(pts)
    out["sites"] = [(i, x, y) for i, (x, y) in enumerate(pts)]
    out["tour"] = [(step, s) for step, s in enumerate(t)]

    r = rng_for(seed, k, "pipeline")
    dims = pipeline.gen_dims(r, tier)
    prices = pipeline.gen_drum(r, tier)
    out["pipeline_dims"] = [(i, d) for i, d in enumerate(dims)]
    out["drum_prices"] = [(j + 1, p) for j, p in enumerate(prices)]

    sn, sk, sedges, cover = sensors.gen(rng_for(seed, k, "sensors"), tier)
    out["sensor_edges"] = list(sedges)
    out["sensor_cover"] = [(c,) for c in cover]
    m, rules, planted = safety.gen(rng_for(seed, k, "safety"), k, tier)
    out["safety_rules"] = [(i + 1,) + rl for i, rl in enumerate(rules)]
    out["safety_planted"] = [(j + 1, planted[j]) for j in range(m)]
    ration_rows, target = rations.gen(rng_for(seed, k, "rations"), tier)
    out["rations"] = ration_rows

    if tier == "S":
        w = [c[2] for c in crate_rows]
        v = [c[3] for c in crate_rows]
        wins = [(s, f, val) for _, s, f, val in out["windows"]]
        wc, wv = claims.window_opts(wins)
        out["claims"] = [(claims.cargo_opt(w, v, cap), wc, wv,
                          claims.drum_opt(prices), claims.tour_opt(pts),
                          claims.cover_min(sn, sedges))]

    out["cases"] = [(seed, k, tier, scen, cap, net.targets[0], net.targets[1],
                     net.targets[2], edit_bound, tlen, sn, sk, m, target)]
    return {name: [(cid,) + tuple(row) for row in rows] for name, rows in out.items()}
