from .sorting import merge_sort

# Module A: 0/1 knapsack. items are (crate_id, weight, value)


def check_items(items, cap):
    if cap < 0:
        raise ValueError(f"capacity {cap} is negative")
    for cid, w, v in items:
        if w < 1:
            raise ValueError(f"crate {cid} has weight {w} (must be at least 1)")
        if v < 0:
            raise ValueError(f"crate {cid} has negative value {v}")


# exact DP over capacity: O(n W) time, n*(W+1) bytes to rebuild the chosen set
def dp_knapsack(items, cap, ops=None):
    check_items(items, cap)
    best = [0] * (cap + 1)
    keep = []
    cells = 0
    for cid, w, v in items:
        if w > cap:
            keep.append(None)
            continue
        old_tail = best[w:]
        cand = [x + v for x in best[:cap + 1 - w]]
        # take crate only if strictly better, so ties keep the earlier choice
        take = bytearray(c > t for c, t in zip(cand, old_tail))
        best = best[:w] + [c if c > t else t for c, t in zip(cand, old_tail)]
        keep.append(take)
        cells += cap + 1 - w
    c = cap
    chosen = []
    for k in range(len(items) - 1, -1, -1):
        cid, w, v = items[k]
        t = keep[k]
        if t is not None and c >= w and t[c - w]:
            chosen.append(cid)
            c -= w
    chosen.reverse()
    if ops is not None:
        ops["items"] = ops.get("items", 0) + len(items)
        ops["cells"] = ops.get("cells", 0) + cells
    return best[cap], chosen


# exhaustive search over all 2^n subsets in Gray-code order (one crate changes per step)
def exhaustive(items, cap, ops=None):
    check_items(items, cap)
    n = len(items)
    inside = [False] * n
    w = v = best = 0
    mask = best_mask = 0
    for k in range(1, 1 << n):
        i = (k & -k).bit_length() - 1
        if inside[i]:
            w -= items[i][1]
            v -= items[i][2]
        else:
            w += items[i][1]
            v += items[i][2]
        inside[i] = not inside[i]
        mask ^= 1 << i
        if w <= cap and v > best:
            best, best_mask = v, mask
    if ops is not None:
        ops["subsets"] = ops.get("subsets", 0) + (1 << n)
    return best, [items[i][0] for i in range(n) if best_mask >> i & 1]


def ratio_before(a, b):
    # value/weight descending as an exact fraction, ties by crate_id ascending
    x = a[2] * b[1]
    y = b[2] * a[1]
    return x > y or (x == y and a[0] < b[0])


# rule of thumb: best value per kg first, skip what does not fit
def greedy_ratio(items, cap, ops=None):
    check_items(items, cap)
    sort_ops = {}
    order = merge_sort(items, ratio_before, sort_ops)
    left, total, chosen = cap, 0, []
    for cid, w, v in order:
        if w <= left:
            left -= w
            total += v
            chosen.append(cid)
    if ops is not None:
        ops["comparisons"] = ops.get("comparisons", 0) + sort_ops.get("comparisons", 0)
        ops["moves"] = ops.get("moves", 0) + sort_ops.get("moves", 0)
        ops["items"] = ops.get("items", 0) + len(items)
    return total, chosen
