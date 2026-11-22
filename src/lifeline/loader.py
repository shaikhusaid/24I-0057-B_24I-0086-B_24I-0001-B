import csv
import hashlib
import os
import sqlite3
import time

VERSION = "master_release_v1"

# tables our modules need, with their key columns (case_id first)
TABLES = {
    "cases": ["case_id", "group_seed", "case_no", "tier", "scenario", "capacity",
              "target_0", "target_1", "target_2", "group_no", "orig_case_id", "pos"],
    "crates": ["case_id", "crate_id", "cat", "weight", "value", "expiry", "serial"],
    "locations": ["case_id", "loc_id", "type", "penalty"],
    "roads": ["case_id", "road_no", "u", "v", "minutes", "cable"],
    "waves": ["case_id", "wave_no", "road_no"],
    "windows": ["case_id", "window_id", "start", "finish", "value"],
    "incidents": ["case_id", "alarm_id", "tick", "priority"],
    "claims": ["case_id", "cargo_opt", "window_count_opt", "window_value_opt"],
}
TEXT = {"case_id", "tier", "type", "group_no", "orig_case_id"}
KEYS = {"cases": ["case_id"], "crates": ["case_id", "crate_id"], "locations": ["case_id", "loc_id"],
        "roads": ["case_id", "road_no"], "waves": ["case_id", "wave_no", "road_no"],
        "windows": ["case_id", "window_id"], "incidents": ["case_id", "alarm_id"],
        "claims": ["case_id"]}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def check_checksums(master_dir, out=print):
    listed = {}
    with open(os.path.join(master_dir, "CHECKSUMS.txt")) as f:
        for line in f:
            if line.strip():
                digest, name = line.split()
                listed[name] = digest
    bad = []
    for name in sorted(listed):
        if name.replace(".csv", "") not in TABLES:
            continue
        path = os.path.join(master_dir, name)
        if not os.path.exists(path) or sha256(path) != listed[name]:
            bad.append(name)
    if bad:
        raise ValueError(f"checksum mismatch or missing file: {', '.join(bad)}")
    out(f"Checksums OK for {len(TABLES)} tables")
    return listed


def build_store(master_dir, db_path, out=print):
    listed = check_checksums(master_dir, out)
    tmp = db_path + ".tmp"
    if os.path.exists(tmp):
        os.remove(tmp)
    con = sqlite3.connect(tmp)
    con.execute("PRAGMA journal_mode=OFF")
    con.execute("PRAGMA synchronous=OFF")
    for table, cols in TABLES.items():
        t0 = time.time()
        decl = ", ".join(f"{c} {'TEXT' if c in TEXT else 'INTEGER'}" for c in cols)
        con.execute(f"CREATE TABLE {table} ({decl}, PRIMARY KEY ({', '.join(KEYS[table])})) WITHOUT ROWID")
        with open(os.path.join(master_dir, table + ".csv"), newline="") as f:
            rd = csv.reader(f)
            header = next(rd)
            data_cols = [c for c in cols if c != "pos"]
            idx = [header.index(c) for c in data_cols]
            conv = [str if c in TEXT else int for c in data_cols]
            rows = ([cv(r[i]) for cv, i in zip(conv, idx)] for r in rd)
            if table == "cases":
                # pos keeps the master order (row order of cases.csv)
                rows = (r + [k] for k, r in enumerate(rows))
            sql = f"INSERT INTO {table} VALUES ({', '.join('?' * len(cols))})"
            con.executemany(sql, rows)
        con.commit()
        n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        out(f"  {table}: {n:,} rows ({time.time() - t0:.0f}s)")
    con.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
    con.execute("INSERT INTO meta VALUES ('version', ?)", (VERSION,))
    for name, digest in listed.items():
        con.execute("INSERT INTO meta VALUES (?, ?)", ("sha256:" + name, digest))
    con.commit()
    con.close()
    os.replace(tmp, db_path)


class Case:
    def __init__(self, info, crates, locations, roads, waves, windows, alarms, claims):
        self.case_id = info["case_id"]
        self.tier = info["tier"]
        self.scenario = info["scenario"]
        self.capacity = info["capacity"]
        self.targets = [info["target_0"], info["target_1"], info["target_2"]]
        self.group_no = info["group_no"]
        self.crates = crates          # (crate_id, cat, weight, value, expiry, serial)
        self.types = [t for _, t, _ in locations]
        self.penalty = [p for _, _, p in locations]
        self.loc_ids = [i for i, _, _ in locations]
        self.roads = roads            # (road_no, u, v, minutes, cable)
        self.waves = waves            # list of road_no lists, in wave order
        self.windows = windows        # (window_id, start, finish, value)
        self.alarms = alarms          # (alarm_id, tick, priority)
        self.claims = claims          # dict or None (tier S only)

    @property
    def V(self):
        return len(self.types)

    @property
    def E(self):
        return len(self.roads)


class Store:
    def __init__(self, db_path):
        if not os.path.exists(db_path):
            raise FileNotFoundError(f"{db_path} not found: run  python main.py setup  first")
        self.con = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        self.version = self.con.execute("SELECT value FROM meta WHERE key='version'").fetchone()[0]
        self._order = None

    def case_ids(self, tier=None):
        if self._order is None:
            self._order = self.con.execute("SELECT case_id, tier FROM cases ORDER BY pos").fetchall()
        return [cid for cid, t in self._order if tier is None or t == tier]

    def sample(self, tier, n, seed):
        ids = self.case_ids(tier)
        return ids[seed % 7::7][:n]

    def load(self, case_id):
        q = self.con.execute
        row = q("SELECT * FROM cases WHERE case_id=?", (case_id,)).fetchone()
        if row is None:
            raise KeyError(f"case {case_id} is not in the master dataset")
        info = dict(zip(TABLES["cases"], row))
        crates = q("SELECT crate_id, cat, weight, value, expiry, serial FROM crates WHERE case_id=? ORDER BY crate_id", (case_id,)).fetchall()
        locations = q("SELECT loc_id, type, penalty FROM locations WHERE case_id=? ORDER BY loc_id", (case_id,)).fetchall()
        roads = q("SELECT road_no, u, v, minutes, cable FROM roads WHERE case_id=? ORDER BY road_no", (case_id,)).fetchall()
        waves = {}
        for w, r in q("SELECT wave_no, road_no FROM waves WHERE case_id=? ORDER BY wave_no, road_no", (case_id,)):
            waves.setdefault(w, []).append(r)
        windows = q("SELECT window_id, start, finish, value FROM windows WHERE case_id=? ORDER BY window_id", (case_id,)).fetchall()
        alarms = q("SELECT alarm_id, tick, priority FROM incidents WHERE case_id=? ORDER BY alarm_id", (case_id,)).fetchall()
        c = q("SELECT cargo_opt, window_count_opt, window_value_opt FROM claims WHERE case_id=?", (case_id,)).fetchone()
        claims = dict(zip(["cargo_opt", "window_count_opt", "window_value_opt"], c)) if c else None
        # groups numbered waves from 0 or from 1: wave i is the i-th smallest wave_no
        wave_list = [waves[k] for k in sorted(waves)]
        return Case(info, crates, locations, roads, wave_list, windows, alarms, claims)
