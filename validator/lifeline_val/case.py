import re

from .spec import tier_for

CID = re.compile(r"^(\d+)-(\d{2})$")


class Case:
    def __init__(self, cid, s):
        self.cid = cid
        m = CID.match(cid)
        self.seed_from_id = int(m.group(1)) if m else None
        self.k = int(m.group(2)) if m else None
        self.tier = tier_for(self.k) if m and self.k <= 49 else None
        self.scen = (self.k % 6) + 1 if m else None
        hdr = ["group_seed", "case_no", "tier", "scenario", "capacity", "target_0",
               "target_1", "target_2", "edit_bound", "tour_length", "sensor_nodes",
               "sensor_k", "safety_vars", "rations_target"]
        self.case_rows = s["cases"]
        self.info = dict(zip(hdr, s["cases"][0])) if s["cases"] else {}
        self.crates = s["crates"]
        self.locs = s["locations"]
        self.roads = s["roads"]
        self.waves_rows = s["waves"]
        self.log_parts = s["radio_log"]
        self.patterns = s["radio_patterns"]
        self.reports = s["radio_reports"]
        self.windows = s["windows"]
        self.alarms = s["incidents"]
        self.sites = s["sites"]
        self.tour = s["tour"]
        self.dims = s["pipeline_dims"]
        self.drum = s["drum_prices"]
        self.sedges = s["sensor_edges"]
        self.cover = s["sensor_cover"]
        self.rules = s["safety_rules"]
        self.planted = s["safety_planted"]
        self.rations = s["rations"]
        self.claims = s["claims"]

    @property
    def V(self):
        return len(self.locs)

    @property
    def E(self):
        return len(self.roads)

    def pen(self):
        p = [0] * self.V
        for lid, t, pen in self.locs:
            p[lid] = pen
        return p

    def types(self):
        t = [None] * self.V
        for lid, ty, pen in self.locs:
            t[lid] = ty
        return t

    def wave_sets(self):
        w = {}
        for no, r in self.waves_rows:
            w.setdefault(no, []).append(r)
        return [w[k] for k in sorted(w)]

    def log(self):
        return "".join(t for _, t in sorted(self.log_parts))

    def targets(self):
        return [self.info.get(f"target_{i}") for i in range(3)]

    def ratio_x10(self):
        return len(self.rules), self.info.get("safety_vars")
