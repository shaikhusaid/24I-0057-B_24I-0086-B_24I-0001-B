from .sorting import merge_sort, upper_bound

# Module C: windows are (window_id, start, finish, value); touching windows are compatible


def check_windows(wins):
    for wid, s, f, v in wins:
        if not s < f:
            raise ValueError(f"window {wid} has start {s} not before finish {f}")
        if v < 0:
            raise ValueError(f"window {wid} has negative value {v}")


def by_finish(a, b):
    return a[2] < b[2] or (a[2] == b[2] and a[0] < b[0])


def _add(ops, sort_ops, **more):
    if ops is None:
        return
    for k, v in sort_ops.items():
        ops[k] = ops.get(k, 0) + v
    for k, v in more.items():
        ops[k] = ops.get(k, 0) + v


# most windows: earliest finish first, optimal by the exchange argument. O(n log n)
def max_count(wins, ops=None):
    check_windows(wins)
    so = {}
    order = merge_sort(wins, by_finish, so)
    chosen, last = [], None
    for w in order:
        if last is None or w[1] >= last:
            chosen.append(w[0])
            last = w[2]
    _add(ops, so, items=len(wins))
    return len(chosen), chosen


# most value: weighted interval DP with binary search for the last compatible window. O(n log n)
def max_value(wins, ops=None):
    check_windows(wins)
    so = {}
    order = merge_sort(wins, by_finish, so)
    finishes = [w[2] for w in order]
    n = len(order)
    best = [0] * (n + 1)
    prev = [0] * n
    bo = {}
    for j, (wid, s, f, v) in enumerate(order):
        # windows 0..p-1 finish at or before s, so they are compatible with j
        p = upper_bound(finishes, s, 0, j, bo)
        prev[j] = p
        take = best[p] + v
        best[j + 1] = take if take > best[j] else best[j]
    chosen = []
    j = n
    while j > 0:
        wid, s, f, v = order[j - 1]
        p = prev[j - 1]
        if best[p] + v > best[j - 1]:
            chosen.append(wid)
            j = p
        else:
            j -= 1
    chosen.reverse()
    _add(ops, so, cells=n, comparisons=bo.get("comparisons", 0), items=n)
    return best[n], chosen


def _greedy(wins, before, ops):
    check_windows(wins)
    so = {}
    order = merge_sort(wins, before, so)
    starts, finishes, chosen = [], [], []
    total = shifts = 0
    bo = {}
    for wid, s, f, v in order:
        # chosen windows are kept sorted by start; check the neighbours only
        i = upper_bound(starts, s, ops=bo)
        if i > 0 and finishes[i - 1] > s:
            continue
        if i < len(starts) and starts[i] < f:
            continue
        starts.insert(i, s)
        finishes.insert(i, f)
        shifts += len(starts) - 1 - i
        chosen.append(wid)
        total += v
    _add(ops, so, comparisons=bo.get("comparisons", 0), shifts=shifts, items=len(wins))
    return total, chosen


# rule of thumb for value: most valuable window first
def value_first(wins, ops=None):
    return _greedy(wins, lambda a, b: a[3] > b[3] or (a[3] == b[3] and a[0] < b[0]), ops)


# rule of thumb for count: shortest window first
def shortest_first(wins, ops=None):
    def before(a, b):
        da, db = a[2] - a[1], b[2] - b[1]
        return da < db or (da == db and a[0] < b[0])
    total, chosen = _greedy(wins, before, ops)
    return len(chosen), chosen
