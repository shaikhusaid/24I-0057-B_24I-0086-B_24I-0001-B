import math
import random

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-"

# size ranges of each tier (Section 3)
RANGES = {
    "S": dict(crates=(8, 20), V=(6, 12), waves=(2, 5), log=(200, 500),
              report=(10, 30), windows=(8, 20), alarms=(10, 40), sites=(5, 9),
              stages=(4, 8), drum=(5, 14), sensors=(6, 14), safety=(6, 15),
              rations=(8, 20)),
    "M": dict(crates=(40, 200), V=(30, 150), waves=(2, 5), log=(2000, 10000),
              report=(30, 150), windows=(50, 300), alarms=(200, 1000),
              sites=(10, 16), stages=(15, 60), drum=(40, 200), sensors=(20, 40),
              safety=(20, 50), rations=(24, 40)),
    "L": dict(crates=(500, 1500), V=(500, 2000), waves=(2, 5),
              log=(20000, 100000), report=(200, 1000), windows=(1000, 3000),
              alarms=(2000, 5000), sites=(200, 500), stages=(100, 300),
              drum=(500, 2000), sensors=(100, 400), safety=(20, 50),
              rations=(50, 100)),
}

# ranges we actually draw from (tier L log kept smaller so the file stays small)
DRAW = {
    "S": RANGES["S"],
    "M": RANGES["M"],
    "L": dict(RANGES["L"], crates=(500, 1500), V=(500, 2000),
              log=(20000, 60000), report=(200, 1000), windows=(1000, 3000),
              alarms=(2000, 5000), sites=(200, 500), stages=(100, 300),
              drum=(500, 2000), sensors=(100, 400)),
}

SCENARIO_NAMES = {1: "Delta Flood", 2: "Mountain Earthquake",
                  3: "Coastal Cyclone", 4: "Urban Flash Flood",
                  5: "Landslide Corridor", 6: "Outbreak Camp"}

TRAP_CASES = (46, 47, 48, 49)


def tier_of(k):
    if k <= 19:
        return "S"
    if k <= 39:
        return "M"
    if k <= 45:
        return "L"
    return "X"


def range_tier(tier):
    return "L" if tier == "X" else tier


def scenario_of(k):
    return (k % 6) + 1


def case_id(seed, k):
    return f"{seed}-{k:02d}"


# every module of every case gets its own random stream from the seed
def rng_for(seed, k, module, attempt=0):
    return random.Random(f"LIFELINE|{seed}|{k:02d}|{module}|{attempt}")


def ceil_div(a, b):
    return -(-a // b)


def frac(rng, lo, hi):
    return lo + (hi - lo) * rng.random()


def isqrt_dist(p, q):
    dx = p[0] - q[0]
    dy = p[1] - q[1]
    return math.isqrt(dx * dx + dy * dy)


def clamp(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


def knapsack_opt(weights, values, cap):
    best = [0] * (cap + 1)
    for w, v in zip(weights, values):
        for c in range(cap, w - 1, -1):
            cand = best[c - w] + v
            if cand > best[c]:
                best[c] = cand
    return best[cap]


def greedy_ratio_value(weights, values, cap):
    n = len(weights)
    order = sorted(range(n), key=lambda i: (_Ratio(values[i], weights[i]), i))
    left, total = cap, 0
    for i in order:
        if weights[i] <= left:
            left -= weights[i]
            total += values[i]
    return total


# compares value/weight exactly with cross multiplication (no floats)
class _Ratio:
    __slots__ = ("v", "w")

    def __init__(self, v, w):
        self.v, self.w = v, w

    def __lt__(self, other):
        return self.v * other.w > other.v * self.w

    def __eq__(self, other):
        return self.v * other.w == other.v * self.w


def levenshtein(a, b):
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            x = prev[j - 1] + (ca != cb)
            y = prev[j] + 1
            z = cur[j - 1] + 1
            cur[j] = x if x <= y and x <= z else (y if y <= z else z)
        prev = cur
    return prev[-1]


def count_overlapping(text, pat):
    c, i = 0, text.find(pat)
    while i != -1:
        c += 1
        i = text.find(pat, i + 1)
    return c
