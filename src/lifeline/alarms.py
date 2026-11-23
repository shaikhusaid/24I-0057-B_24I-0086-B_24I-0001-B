from .heap import MinHeap
from .sorting import merge_sort

# Module D: alarms are (alarm_id, tick, priority). One alarm is released per tick,
# the most urgent one present: priority descending, tick ascending, alarm_id ascending.


def check_alarms(alarms):
    seen = set()
    for aid, t, p in alarms:
        if aid in seen:
            raise ValueError(f"alarm id {aid} appears twice")
        seen.add(aid)
        if t < 0:
            raise ValueError(f"alarm {aid} has negative tick {t}")
        if not 1 <= p <= 10:
            raise ValueError(f"alarm {aid} has priority {p} (must be 1..10)")


def urgency_key(a):
    return (-a[2], a[1], a[0])


def _arrivals(alarms, ops):
    check_alarms(alarms)
    po = {}
    order = merge_sort(alarms, lambda a, b: (a[1], a[0]) < (b[1], b[0]), po)
    if ops is not None:
        ops["pre_comparisons"] = ops.get("pre_comparisons", 0) + po.get("comparisons", 0)
        ops["pre_moves"] = ops.get("pre_moves", 0) + po.get("moves", 0)
    return order


# primary: our binary heap. O(m log q)
def release_heap(alarms, ops=None):
    order = _arrivals(alarms, ops)
    h = MinHeap()
    out = []
    i, n = 0, len(order)
    t = order[0][1] if n else 0
    while i < n or len(h):
        if not len(h) and order[i][1] > t:
            t = order[i][1]          # idle until the next arrival
        while i < n and order[i][1] <= t:
            a = order[i]
            h.push(urgency_key(a), a)
            i += 1
        _, a = h.pop()
        out.append((a[0], a[1], a[2], t))
        t += 1
    h.report(ops)
    return out


# baseline: a list kept sorted by urgency, least urgent first, so the top is at the end. O(m q)
def release_sorted_list(alarms, ops=None):
    order = _arrivals(alarms, ops)
    lst = []
    out = []
    comps = shifts = 0
    i, n = 0, len(order)
    t = order[0][1] if n else 0
    while i < n or lst:
        if not lst and order[i][1] > t:
            t = order[i][1]
        while i < n and order[i][1] <= t:
            a = order[i]
            k = urgency_key(a)
            j = len(lst)
            # walk left past the more urgent alarms, then insert
            while j > 0:
                comps += 1
                if urgency_key(lst[j - 1]) < k:
                    j -= 1
                else:
                    break
            shifts += len(lst) - j
            lst.insert(j, a)
            i += 1
        a = lst.pop()
        out.append((a[0], a[1], a[2], t))
        t += 1
    if ops is not None:
        ops["comparisons"] = ops.get("comparisons", 0) + comps
        ops["moves"] = ops.get("moves", 0) + shifts
    return out


def wait_stats(released):
    if not released:
        return {"released": 0, "mean_wait": 0, "max_wait": 0, "urgent_mean_wait": 0}
    waits = [r - t for _, t, p, r in released]
    urgent = [r - t for _, t, p, r in released if p >= 9]
    return {"released": len(released), "mean_wait": sum(waits) / len(waits), "max_wait": max(waits),
            "urgent_mean_wait": sum(urgent) / len(urgent) if urgent else 0}


# waiting alarms over time (arrived and not yet released), at most `points` samples
def queue_curve(released, points=200):
    if not released:
        return []
    events = {}
    for _, t, _, r in released:
        events[t] = events.get(t, 0) + 1
        events[r + 1] = events.get(r + 1, 0) - 1
    ticks = sorted(events)
    curve, q = [], 0
    for t in ticks:
        q += events[t]
        curve.append((t, q))
    step = max(1, len(curve) // points)
    return curve[::step] + ([curve[-1]] if (len(curve) - 1) % step else [])
