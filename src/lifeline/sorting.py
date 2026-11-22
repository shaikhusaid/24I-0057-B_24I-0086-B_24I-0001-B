# bottom-up merge sort: stable, O(n log n), no recursion depth limit
def merge_sort(items, before, ops=None):
    a = list(items)
    n = len(a)
    b = [None] * n
    comps = moves = 0
    width = 1
    while width < n:
        for lo in range(0, n, 2 * width):
            mid = min(lo + width, n)
            hi = min(lo + 2 * width, n)
            i, j, k = lo, mid, lo
            while i < mid and j < hi:
                comps += 1
                if before(a[j], a[i]):
                    b[k] = a[j]
                    j += 1
                else:
                    b[k] = a[i]
                    i += 1
                k += 1
            while i < mid:
                b[k] = a[i]
                i += 1
                k += 1
            while j < hi:
                b[k] = a[j]
                j += 1
                k += 1
            moves += hi - lo
        a, b = b, a
        width *= 2
    if ops is not None:
        ops["comparisons"] = ops.get("comparisons", 0) + comps
        ops["moves"] = ops.get("moves", 0) + moves
    return a


# first index i in sorted keys with keys[i] > x
def upper_bound(keys, x, lo=0, hi=None, ops=None):
    if hi is None:
        hi = len(keys)
    steps = 0
    while lo < hi:
        mid = (lo + hi) // 2
        steps += 1
        if keys[mid] <= x:
            lo = mid + 1
        else:
            hi = mid
    if ops is not None:
        ops["comparisons"] = ops.get("comparisons", 0) + steps
    return lo
