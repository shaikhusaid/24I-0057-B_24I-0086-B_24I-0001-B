import csv
import gc
import multiprocessing as mp
import os
import platform
import statistics
import sys
import time
import tracemalloc

from . import alarms as D
from . import cable as F
from . import instances as I
from . import inventory as A
from . import routes as B
from . import scheduling as C
from .loader import Store

COLUMNS = ["module", "experiment", "algorithm", "instance", "size", "size2", "time_s", "time_iqr_s",
           "ops", "mem_bytes", "status", "note"]
LIMIT = 300          # seconds: a run longer than this is DNF
RUNS = 5             # timed runs after one discarded warm-up
SEED = 4

# main operation counted per algorithm (Section 7.3 families); everything else goes in the note
MAIN_OP = {"dp": "cells", "greedy_ratio": "comparisons", "exhaustive": "subsets",
           "weighted_dp": "comparisons", "value_first": "comparisons",
           "earliest_finish": "comparisons", "shortest_first": "comparisons",
           "dijkstra": "relaxations", "bellman_ford": "relaxations", "bfs": "edges_examined",
           "heap": "comparisons", "sorted_list": "comparisons",
           "kruskal": "find_steps", "prim_array": "key_scans"}


# ---------------------------------------------------------------- experiments
def _items(store, n, W):
    return {"items": I.crate_pool(store, n), "cap": W, "label": f"pool of {n} crates from {I.POOL_START}"}


def _exh_items(store, n, W):
    items = I.crate_pool(store, n)
    cap = 2 * sum(w for _, w, _ in items) // 5
    return {"items": items, "cap": cap, "label": f"pool of {n} crates, capacity 40% of their weight", "size2": cap}


def _wins(store, n, _):
    return {"wins": I.window_pool(store, n), "label": f"pool of {n} windows from {I.POOL_START}"}


def _alarms(store, m, _):
    return {"alarms": I.alarm_pool(store, m), "label": f"pool of {m} alarms from {I.POOL_START}"}


def _net(store, V, _):
    if V <= 3000:
        cid, n, roads, pen = I.master_network(store, V)
        label = f"master case {cid}"
    else:
        roads, pen = I.synthetic_network(V, 0.5, SEED)
        n, label = V, f"synthetic graph, seed {SEED}, E = 1.5 V"
    return {"adj": B.build_adj(n, roads), "pen": pen, "roads": roads, "label": label, "size": n,
            "size2": len(roads)}


def _corridor(store, V, _):
    roads, pen = I.synthetic_network(V, 0.1, SEED, corridor=True)
    return {"adj": B.build_adj(V, roads), "pen": pen, "roads": roads,
            "label": f"synthetic corridor, seed {SEED}, E = 1.1 V", "size2": len(roads)}


def _value_note(out):
    return f"value {out[0]}"


EXPERIMENTS = [
    # round, module, name, sizes, size2, builder, {algorithm: function of the instance}, note maker
    (1, "A", "knapsack_vary_n", [125, 250, 500, 1000, 2000, 4000], 1000, _items,
     {"dp": lambda x, ops: A.dp_knapsack(x["items"], x["cap"], ops),
      "greedy_ratio": lambda x, ops: A.greedy_ratio(x["items"], x["cap"], ops)}, _value_note),
    (1, "A", "knapsack_vary_W", [250, 500, 1000, 2000, 4000, 8000], 1000,
     lambda st, W, n: dict(_items(st, n, W), size2=n),
     {"dp": lambda x, ops: A.dp_knapsack(x["items"], x["cap"], ops),
      "greedy_ratio": lambda x, ops: A.greedy_ratio(x["items"], x["cap"], ops)}, _value_note),
    (1, "C", "windows_value", [250, 500, 1000, 2000, 4000, 8000, 16000], None, _wins,
     {"weighted_dp": lambda x, ops: C.max_value(x["wins"], ops),
      "value_first": lambda x, ops: C.value_first(x["wins"], ops)}, _value_note),
    (1, "C", "windows_count", [250, 500, 1000, 2000, 4000, 8000, 16000], None, _wins,
     {"earliest_finish": lambda x, ops: C.max_count(x["wins"], ops),
      "shortest_first": lambda x, ops: C.shortest_first(x["wins"], ops)}, _value_note),
    (2, "B", "routes_master", [8, 32, 128, 512, 2048, 4096], None, _net,
     {"dijkstra": lambda x, ops: B.dijkstra(x["adj"], x["pen"], 0, ops),
      "bellman_ford": lambda x, ops: B.bellman_ford(x["adj"], x["pen"], 0, ops),
      "bfs": lambda x, ops: B.bfs(x["adj"], 0, ops)}, None),
    (2, "B", "routes_corridor", [250, 500, 1000, 2000, 4000], None, _corridor,
     {"dijkstra": lambda x, ops: B.dijkstra(x["adj"], x["pen"], 0, ops),
      "bellman_ford": lambda x, ops: B.bellman_ford(x["adj"], x["pen"], 0, ops)}, None),
    (2, "F", "cable_master", [8, 32, 128, 512, 2048, 4096], None, _net,
     {"kruskal": lambda x, ops: F.kruskal(x["adj"], x["roads"], 0, ops),
      "prim_array": lambda x, ops: F.prim_array(x["adj"], x["roads"], 0, ops)},
     lambda out: f"total cable {out[0]}"),
    (3, "D", "alarm_queue", [500, 1000, 2000, 4000, 8000, 16000, 32000], None, _alarms,
     {"heap": lambda x, ops: D.release_heap(x["alarms"], ops),
      "sorted_list": lambda x, ops: D.release_sorted_list(x["alarms"], ops)},
     lambda out: f"mean wait {D.wait_stats(out)['mean_wait']:.1f} ticks, max wait {D.wait_stats(out)['max_wait']}"),
    (3, "A", "knapsack_exhaustive", [6, 9, 13, 18, 25, 35], None, _exh_items,
     {"exhaustive": lambda x, ops: A.exhaustive(x["items"], x["cap"], ops),
      "dp": lambda x, ops: A.dp_knapsack(x["items"], x["cap"], ops)}, _value_note),
]


# ---------------------------------------------------------------- measuring
def _measure(conn, db, exp_index, algo, size, runs):
    rnd, module, name, sizes, size2, build, algos, note = EXPERIMENTS[exp_index]
    store = Store(db)
    x = build(store, size, size2)
    fn = algos[algo]
    gc.collect()
    gc.disable()
    t0 = time.perf_counter()
    out = fn(x, None)                       # warm-up, discarded
    conn.send(("warm", time.perf_counter() - t0))
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        fn(x, None)
        times.append(time.perf_counter() - t0)
        conn.send(("run", times[-1]))
    gc.enable()
    ops = {}
    fn(x, ops)
    tracemalloc.start()
    fn(x, None)
    mem = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    conn.send(("done", {"times": times, "ops": ops, "mem": mem, "label": x["label"],
                        "size": x.get("size", size), "size2": x.get("size2", size2),
                        "note": note(out) if note else ""}))


def run_point(db, exp_index, algo, size, runs=RUNS, limit=LIMIT):
    parent, child = mp.Pipe()
    p = mp.Process(target=_measure, args=(child, db, exp_index, algo, size, runs))
    p.start()
    result = None
    while True:
        if not parent.poll(limit):
            p.terminate()
            p.join()
            return None                     # one run went over the limit: DNF
        kind, value = parent.recv()
        if kind == "done":
            result = value
            break
    p.join()
    return result


def quartiles(xs):
    q = statistics.quantiles(xs, n=4, method="inclusive")
    return q[0], statistics.median(xs), q[2]


def hardware():
    cpu = platform.processor() or "unknown"
    try:
        if sys.platform == "win32":
            import winreg
            k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
            cpu = winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
        elif os.path.exists("/proc/cpuinfo"):
            for line in open("/proc/cpuinfo"):
                if line.startswith("model name"):
                    cpu = line.split(":", 1)[1].strip()
                    break
    except OSError:
        pass
    ram = "unknown"
    try:
        if sys.platform == "win32":
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("len", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong),
                            ("avail", ctypes.c_ulonglong), ("tp", ctypes.c_ulonglong), ("ap", ctypes.c_ulonglong),
                            ("tv", ctypes.c_ulonglong), ("av", ctypes.c_ulonglong), ("ae", ctypes.c_ulonglong)]
            m = MS()
            m.len = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            ram = f"{m.total / 2**30:.1f} GB"
        elif os.path.exists("/proc/meminfo"):
            kb = int(open("/proc/meminfo").readline().split()[1])
            ram = f"{kb / 2**20:.1f} GB"
    except (OSError, AttributeError, ValueError):
        pass
    return [f"CPU: {cpu}", f"Logical cores: {os.cpu_count()} (runs are single-threaded)", f"RAM: {ram}",
            f"OS: {platform.platform()}", f"Python: {platform.python_version()} ({platform.python_implementation()})"]


def _fmt_ops(ops):
    return "; ".join(f"{k} {v}" for k, v in sorted(ops.items()))


def run_round(db, results_dir, rnd, quick=False, out=print):
    os.makedirs(results_dir, exist_ok=True)
    path = os.path.join(results_dir, "results.csv")
    keep = []
    names = {e[2] for e in EXPERIMENTS if e[0] == rnd}
    if os.path.exists(path):
        with open(path, newline="") as f:
            keep = [r for r in csv.DictReader(f) if r["experiment"] not in names]
    rows = []
    with open(os.path.join(results_dir, "hardware.txt"), "w", newline="\n") as f:
        f.write("\n".join(hardware()) + "\n")
    for idx, (r, module, name, sizes, size2, build, algos, note) in enumerate(EXPERIMENTS):
        if r != rnd:
            continue
        if quick:
            sizes = sizes[:3]
        out("")
        out(f"Experiment {name} (module {module})")
        for algo in algos:
            dnf = False
            for size in sizes:
                base = {"module": module, "experiment": name, "algorithm": algo, "size": size,
                        "size2": size2 if size2 is not None else ""}
                if dnf:
                    rows.append(dict(base, instance="", time_s="", time_iqr_s="", ops="", mem_bytes="",
                                     status="DNF", note="not run: a smaller size already went over 5 minutes"))
                    continue
                t0 = time.time()
                res = run_point(db, idx, algo, size, runs=1 if quick else RUNS)
                if res is None:
                    dnf = True
                    rows.append(dict(base, instance="", time_s="", time_iqr_s="", ops="", mem_bytes="",
                                     status="DNF", note=f"a run took more than {LIMIT} s"))
                    out(f"  {algo:<16} size {size:>6}: DNF (over {LIMIT} s)")
                    continue
                ts = res["times"]
                q1, med, q3 = quartiles(ts) if len(ts) >= 2 else (ts[0], ts[0], ts[0])
                rows.append(dict(base, instance=res["label"], size=res["size"], size2=res["size2"],
                                 time_s=f"{med:.6g}", time_iqr_s=f"{q3 - q1:.3g}",
                                 ops=res["ops"].get(MAIN_OP[algo], ""), mem_bytes=res["mem"], status="OK",
                                 note="; ".join(x for x in [res["note"], _fmt_ops(res["ops"])] if x)))
                out(f"  {algo:<16} size {res['size']:>6}: median {med:.4g} s, IQR {q3 - q1:.2g} s "
                    f"({time.time() - t0:.0f} s wall)")
    with open(path, "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=COLUMNS)
        wr.writeheader()
        for r in keep + rows:
            wr.writerow(r)
    out("")
    out(f"Wrote {len(rows)} rows for round {rnd} to {os.path.relpath(path)}")
