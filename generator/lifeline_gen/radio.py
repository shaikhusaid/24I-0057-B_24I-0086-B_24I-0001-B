from .common import ALPHABET, DRAW, range_tier, levenshtein, count_overlapping

COMMON = ["SOS", "MAYDAY", "COPY", "ROGER", "OVER", "OUT", "NEED", "SEND",
          "ETA", "CONVOY", "TRUCK", "DEPOT", "HQ", "SHELTER", "HOSP", "ROAD",
          "CLOSED", "OPEN", "SECTOR", "GRID", "STATUS", "OK", "URGENT", "CHECK"]
WORDS = {
    1: ["FLOOD", "WATER", "FOOD", "LEVEE", "BOAT", "RAISED", "VILLAGE",
        "SUBMERGED", "PUMP", "RATIONS", "EMBANKMENT"],
    2: ["QUAKE", "AFTERSHOCK", "INJURED", "MED", "TOOLS", "RUBBLE", "TRAPPED",
        "STRETCHER", "SURGEON", "VALLEY", "SPLINT"],
    3: ["CYCLONE", "SURGE", "PORT", "BOATS", "FISHERS", "WIND", "EVAC",
        "WINDOW", "TIDE", "STATIC", "JETTY"],
    4: ["FLASH", "STREET", "METRO", "UNDERPASS", "CAR", "ROOF", "CALLS",
        "RARE", "PUMP", "BLOCK", "TOWER"],
    5: ["SLIDE", "GORGE", "HIGHWAY", "KM", "CUTOFF", "BRIDGE", "DEBRIS",
        "CORRIDOR", "DOZER", "ROCKFALL", "PASS"],
    6: ["OUTBREAK", "CAMP", "CLINIC", "ORS", "VACCINE", "COLDCHAIN", "WATER",
        "QUARANTINE", "BEACON", "TENT", "FEVER"],
}
LENGTHS = (2, 4, 8, 12, 20, 40)


def _word(rng, scen):
    w = rng.choice(WORDS[scen]) if rng.random() < 0.6 else rng.choice(COMMON)
    if rng.random() < 0.35:
        w += "-" + str(rng.randint(0, 99))
    return w


def _message(rng, scen):
    words = [_word(rng, scen) for _ in range(rng.randint(2, 6))]
    if scen == 2 and rng.random() < 0.25:
        words = ["SOS"] * rng.randint(2, 5) + words
    return "_".join(words) + "--"


def _speech(rng, scen, n):
    parts, size = [], 0
    while size < n:
        m = _message(rng, scen)
        parts.append(m)
        size += len(m)
    return "".join(parts)[:n]


def _noisy(rng, text, rate):
    out = list(text)
    for i in range(len(out)):
        if rng.random() < rate:
            out[i] = rng.choice(ALPHABET)
    for _ in range(max(1, len(out) // 400)):
        L = rng.randint(5, 20)
        s = rng.randrange(max(1, len(out) - L))
        for i in range(s, min(len(out), s + L)):
            out[i] = rng.choice(ALPHABET)
    return "".join(out)


def gen_log(rng, scen, tier, trap49=False):
    lo, hi = DRAW[range_tier(tier)]["log"]
    if trap49:
        return _near_miss_log(rng)
    for _attempt in range(200):
        n = rng.randint(lo, hi)
        if scen == 6:
            beacon = "BEACON_CAMP-" + str(rng.randint(1, 9)) + "_" + \
                     rng.choice(["ORS", "MED", "WATER"]) + "_OK"
            parts, size = [], 0
            while size < n:
                if rng.random() < 0.7:
                    m = beacon
                else:
                    m = _message(rng, scen)
                m += "_" * rng.randint(6, 14)
                parts.append(m)
                size += len(m)
            log = "".join(parts)[:n]
            if 4 * log.count("_") < n:
                continue
        elif scen == 3:
            log = _noisy(rng, _speech(rng, scen, n), 0.07)
            missing = [c for c in ALPHABET if c not in log]
            if len(set(log)) < 32:
                lst = list(log)
                for c in missing:
                    lst[rng.randrange(n)] = c
                log = "".join(lst)
            if len(set(log)) < 30:
                continue
        else:
            log = _speech(rng, scen, n)
        return log
    raise RuntimeError("log construction failed")


# trap 49: almost all 'A' with short bursts of speech
def _near_miss_log(rng):
    n = rng.randint(60000, 90000)
    lst = ["A"] * n
    bursts = rng.randint(15, 30)
    for _ in range(bursts):
        speech = _speech(rng, 2, rng.randint(20, 120)).replace("Z", "Y")
        s = rng.randrange(1, n - len(speech) - 1)
        lst[s:s + len(speech)] = list(speech)
    return "".join(lst)


def split_parts(rng, log):
    parts, i = [], 0
    while i < len(log):
        step = rng.randint(6000, 10000)
        parts.append(log[i:i + step])
        i += step
    return parts


# 6 patterns: some cut from the log, some with the last symbol changed
def gen_patterns(rng, log, trap49=False):
    if trap49:
        pats = ["AA"]
        i = max(2, log.find("--"))
        pats.append(log[i - 2:i + 2])
        others = sorted(set(log) - {"A", "Z"})
        for L in (8, 12, 20):
            pats.append("A" * (L - 1) + rng.choice(others))
        pats.append("A" * 39 + "Z")
        return [(p, count_overlapping(log, p)) for p in pats]
    n = len(log)
    for _attempt in range(500):
        pats = []
        for idx, L in enumerate(LENGTHS):
            s = rng.randrange(n - L + 1)
            sub = log[s:s + L]
            if idx <= 1 or (idx <= 4 and rng.random() < 0.5):
                pats.append(sub)
            else:
                c = rng.choice([x for x in ALPHABET if x != sub[-1]])
                pats.append(sub[:-1] + c)
        counts = [count_overlapping(log, p) for p in pats]
        if sum(c > 0 for c in counts) >= 2 and counts[5] == 0:
            return list(zip(pats, counts))
    raise RuntimeError("pattern construction failed")


def gen_reports(rng, scen, tier):
    lo, hi = DRAW[range_tier(tier)]["report"]
    rate = 0.18 if scen == 3 else 0.10
    for _attempt in range(200):
        la = rng.randint(lo, hi)
        a = _speech(rng, scen, la)
        b = list(a)
        edits = rng.randint(max(1, la // 25), max(2, int(la * rate)))
        for _ in range(edits):
            op = rng.random()
            if op < 0.5 and b:
                i = rng.randrange(len(b))
                b[i] = rng.choice([c for c in ALPHABET if c != b[i]])
            elif op < 0.75:
                b.insert(rng.randrange(len(b) + 1), rng.choice(ALPHABET))
            elif b:
                del b[rng.randrange(len(b))]
        b = "".join(b)
        if lo <= len(b) <= hi and a != b:
            return a, b, levenshtein(a, b)
    raise RuntimeError("report construction failed")
