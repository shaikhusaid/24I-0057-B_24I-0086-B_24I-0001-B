from .spec import ALPHABET, PENALTIES, PATTERN_LENGTHS, ranges_for


def _rng(E, rule, what, n, lohi):
    lo, hi = lohi
    if not (lo <= n <= hi):
        E.append((rule, f"{what} = {n:,} outside {lo:,}..{hi:,}"))


def _vals(E, rule, what, values, lo, hi, limit=3):
    bad = [x for x in values if not (lo <= x <= hi)]
    if bad:
        E.append((rule, f"{what}: {len(bad)} value(s) outside {lo}..{hi}, e.g. {bad[:limit]}"))


def _consecutive(E, what, ids, start):
    if list(ids) != list(range(start, start + len(ids))):
        E.append(("V3", f"{what} is not {start}, {start + 1}, ... without gaps or repeats"))


def v1(c, E, seed):
    if c.k is None:
        E.append(("V1", f"case_id {c.cid!r} is not '<seed>-<two digits>'"))
        return
    if c.k > 49:
        E.append(("V1", f"case number {c.k} outside 00..49"))
    if len(c.case_rows) != 1:
        E.append(("V1", f"{len(c.case_rows)} rows in sheet cases (need exactly 1)"))
        if not c.case_rows:
            return
    i = c.info
    if seed is not None and c.seed_from_id != seed:
        E.append(("V1", f"case_id prefix {c.seed_from_id} != group seed {seed}"))
    if i.get("group_seed") != c.seed_from_id:
        E.append(("V1", f"group_seed {i.get('group_seed')} does not match case_id {c.cid}"))
    if i.get("case_no") != c.k:
        E.append(("V1", f"case_no {i.get('case_no')} does not match case_id {c.cid}"))
    if i.get("tier") != c.tier:
        E.append(("V1", f"tier {i.get('tier')!r} wrong for case {c.k} (must be {c.tier})"))
    if i.get("scenario") != c.scen:
        E.append(("V1", f"scenario {i.get('scenario')} wrong for case {c.k} (must be {c.scen})"))
    for sheet, rows in (("radio_reports", c.reports),):
        if len(rows) != 1:
            E.append(("V1", f"{len(rows)} rows in {sheet} (need exactly 1)"))
    if c.tier == "S" and len(c.claims) != 1:
        E.append(("V1", "tier S case needs exactly one row in claims"))
    if c.tier != "S" and c.claims:
        E.append(("V1", "claims rows are for tier S only"))


def v2(c, E):
    R = ranges_for(c.k)
    i = c.info
    n = len(c.crates)
    _rng(E, "V2", "number of crates", n, R["crates"])
    _vals(E, "V2", "crate cat", [r[1] for r in c.crates], 0, 4)
    _vals(E, "V2", "crate weight", [r[2] for r in c.crates], 1, 20)
    _vals(E, "V2", "crate value", [r[3] for r in c.crates], 10, 100)
    _vals(E, "V2", "crate expiry", [r[4] for r in c.crates], 0, 999)
    _vals(E, "V2", "crate serial", [r[5] for r in c.crates], 10_000_000, 99_999_999)
    T = sum(r[2] for r in c.crates)
    cap = i.get("capacity")
    if not (cap >= 1 and 10 * cap >= T and 10 * cap <= 7 * T):
        E.append(("V2", f"capacity {cap} is not 10%..70% of total crate weight {T} (or < 1)"))
    V, Ecount = c.V, c.E
    _rng(E, "V2", "locations V", V, R["V"])
    if not (V - 1 <= Ecount <= 3 * V):
        E.append(("V2", f"roads E = {Ecount} outside V-1..3V = {V - 1}..{3 * V}"))
    bad_t = [r[1] for r in c.locs if r[1] not in ("D", "S", "H", "J")]
    if bad_t:
        E.append(("V2", f"location type not in D/S/H/J: {bad_t[:3]}"))
    bad_p = [r[2] for r in c.locs if r[2] not in PENALTIES]
    if bad_p:
        E.append(("V2", f"penalty not in {{0,1,2,4,6}}: {bad_p[:3]}"))
    _vals(E, "V2", "road minutes", [r[3] for r in c.roads], 1, 60)
    _vals(E, "V2", "road cable", [r[4] for r in c.roads], 1, 100)
    _rng(E, "V2", "number of waves", len({r[0] for r in c.waves_rows}), R["waves"])
    log = c.log()
    _rng(E, "V2", "log length", len(log), R["log"])
    if set(log) - ALPHABET:
        E.append(("V2", f"log uses symbols outside the alphabet: {sorted(set(log) - ALPHABET)[:5]}"))
    for part, text in c.log_parts:
        if len(text) > 10000:
            E.append(("V2", f"log part {part} holds {len(text)} symbols (> 10,000)"))
    lens = tuple(len(p[1]) for p in sorted(c.patterns))
    if len(c.patterns) != 6 or lens != PATTERN_LENGTHS:
        E.append(("V2", f"patterns must be six of lengths {PATTERN_LENGTHS}, got {lens}"))
    for _, p, cnt in c.patterns:
        if set(p) - ALPHABET:
            E.append(("V2", f"pattern {p!r} uses symbols outside the alphabet"))
    for a, b in c.reports:
        _rng(E, "V2", "length of report_a", len(a), R["report"])
        _rng(E, "V2", "length of report_b", len(b), R["report"])
        if (set(a) | set(b)) - ALPHABET:
            E.append(("V2", "a report uses symbols outside the alphabet"))
    _rng(E, "V2", "number of windows", len(c.windows), R["windows"])
    for wid, s, f, v in c.windows:
        if not (0 <= s < f <= 1440) or not (5 <= f - s <= 480) or not (1 <= v <= 100):
            E.append(("V2", f"window {wid} ({s}, {f}, value {v}) breaks 0<=start<finish<=1440, "
                            "duration 5..480 or value 1..100"))
            break
    if len(c.windows) >= 8:
        starts = {}
        for wid, s, f, v in c.windows:
            starts.setdefault(s, set()).add(wid)
        touch = sum(len(starts.get(f, set()) - {wid}) for wid, s, f, v in c.windows)
        if touch < 2:
            E.append(("V2", f"only {touch} touching pair(s) of windows (need >= 2)"))
    na = len(c.alarms)
    _rng(E, "V2", "number of alarms", na, R["alarms"])
    ticks = [a[1] for a in c.alarms]
    pr = [a[2] for a in c.alarms]
    _vals(E, "V2", "alarm priority", pr, 1, 10)
    if ticks and ticks[0] != 0:
        E.append(("V2", f"first alarm tick is {ticks[0]}, must start at 0"))
    if any(ticks[j] < ticks[j - 1] for j in range(1, na)) or any(t < 0 for t in ticks):
        E.append(("V2", "alarm ticks decrease (must never decrease)"))
    if c.tier in ("M", "L") and na:
        T1 = ticks[-1] + 1
        if not (12 * T1 <= 10 * na <= 18 * T1):
            E.append(("V2", f"alarms per tick {na / T1:.3f} outside 1.2..1.8"))
        if len(set(pr)) < 6 or 1 not in pr:
            E.append(("V2", f"priorities {sorted(set(pr))}: need >= 6 distinct including 1"))
    _rng(E, "V2", "number of sites", len(c.sites), R["sites"])
    _vals(E, "V2", "site x", [s[1] for s in c.sites], 0, 999)
    _vals(E, "V2", "site y", [s[2] for s in c.sites], 0, 999)
    if len({(s[1], s[2]) for s in c.sites}) != len(c.sites):
        E.append(("V2", "two sites are equal"))
    _rng(E, "V2", "pipeline stages", len(c.dims) - 1, R["stages"])
    _vals(E, "V2", "pipeline dim", [d[1] for d in c.dims], 2, 100)
    L = len(c.drum)
    _rng(E, "V2", "drum length", L, R["drum"])
    pr_ = [p for _, p in sorted(c.drum)]
    _vals(E, "V2", "drum price", pr_, 1, 500)
    if pr_ and all(pr_[j - 1] == pr_[0] * j for j in range(1, L + 1)):
        E.append(("V2", "drum prices are all proportional to length"))
    sn = i.get("sensor_nodes")
    _rng(E, "V2", "sensor_nodes", sn, R["sensors"])
    if len(c.sedges) < sn - 1:
        E.append(("V2", f"{len(c.sedges)} sensor edges < n - 1 = {sn - 1}"))
    m = i.get("safety_vars")
    _rng(E, "V2", "safety_vars", m, R["safety"])
    r = len(c.rules)
    if not (20 * m <= 10 * r <= 60 * m):
        E.append(("V2", f"rules per switch {r}/{m} = {r / m:.2f} outside 2.0..6.0"))
    _rng(E, "V2", "number of ration quantities", len(c.rations), R["rations"])
    _vals(E, "V2", "ration value", [x[1] for x in c.rations], 1, 1000)
    _vals(E, "V2", "ration planted flag", [x[2] for x in c.rations], 0, 1)
    if not (i.get("rations_target") or 0) > 0:
        E.append(("V2", "rations_target must be positive"))
