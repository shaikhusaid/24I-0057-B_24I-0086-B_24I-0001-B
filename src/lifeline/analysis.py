import csv
import math
import os

# Growth fits, tables and plots from results/results.csv. numpy and matplotlib are used here
# only for fitting and plotting the measurements, never inside an algorithm being evaluated.

T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228}

NAMES = {
    "dp": "Capacity DP (exact)", "greedy_ratio": "Value-per-kg greedy", "exhaustive": "Gray-code exhaustive search",
    "weighted_dp": "Weighted interval DP (exact)", "value_first": "Most-valuable-first greedy",
    "earliest_finish": "Earliest-finish greedy (exact)", "shortest_first": "Shortest-first greedy",
    "dijkstra": "Dijkstra, our binary heap", "bellman_ford": "Bellman-Ford, early stop",
    "bfs": "Level-by-level search (fewest roads)",
    "heap": "Binary-heap queue", "sorted_list": "Sorted-list queue",
    "kruskal": "Kruskal, counting sort + union-find", "prim_array": "Prim with key array",
}
SIZE_LABEL = {
    "knapsack_vary_n": ("number of crates n (W = 1000 kg)", "n"),
    "knapsack_vary_W": ("truck capacity W in kg (n = 1000 crates)", "W"),
    "knapsack_exhaustive": ("number of crates n", "n"),
    "windows_value": ("number of rescue windows n", "n"),
    "windows_count": ("number of rescue windows n", "n"),
    "routes_master": ("number of locations V", "V"),
    "routes_corridor": ("number of locations V (corridor graph)", "V"),
    "cable_master": ("number of locations V", "V"),
    "alarm_queue": ("number of alarms m", "m"),
}
SEMILOG = {("knapsack_exhaustive", "exhaustive")}


def read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def fit(xs, ys):
    import numpy as np
    x, y = np.array(xs, float), np.array(ys, float)
    k = len(x)
    A = np.vstack([x, np.ones(k)]).T
    (b, a), *_ = np.linalg.lstsq(A, y, rcond=None)
    pred = a + b * x
    ss_res = float(((y - pred) ** 2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1 - ss_res / ss_tot if ss_tot else 1.0
    se = math.sqrt(ss_res / (k - 2) / float(((x - x.mean()) ** 2).sum())) if k > 2 else float("nan")
    t = T95.get(k - 2, 2.0)
    return float(b), float(a), r2, (float(b - t * se), float(b + t * se))


def growth(rows):
    groups = {}
    for r in rows:
        groups.setdefault((r["module"], r["experiment"], r["algorithm"]), []).append(r)
    out = []
    for (module, exp, algo), rs in groups.items():
        ok = [r for r in rs if r["status"] == "OK" and float(r["time_s"]) > 0]
        if len(ok) < 5:
            continue
        semilog = (exp, algo) in SEMILOG
        xs = [float(r["size"]) if semilog else math.log2(float(r["size"])) for r in ok]
        ys = [math.log2(float(r["time_s"])) for r in ok]
        b, a, r2, ci = fit(xs, ys)
        # predict the largest finished size from the others
        b2, a2, _, _ = fit(xs[:-1], ys[:-1])
        pred = 2 ** (a2 + b2 * xs[-1])
        meas = float(ok[-1]["time_s"])
        ops_slope = ""
        ox = [r for r in ok if r["ops"] not in ("", "0")]
        if len(ox) >= 5:
            ob, _, _, _ = fit([float(r["size"]) if semilog else math.log2(float(r["size"])) for r in ox],
                              [math.log2(float(r["ops"])) for r in ox])
            ops_slope = f"{2 ** ob:.3f}" if semilog else f"{ob:.3f}"
        row = {"module": module, "experiment": exp, "algorithm": algo, "points": len(ok),
               "scale": "semi-log" if semilog else "log-log",
               "slope_or_base": f"{2 ** b:.3f}" if semilog else f"{b:.3f}",
               "ci95_low": f"{2 ** ci[0]:.3f}" if semilog else f"{ci[0]:.3f}",
               "ci95_high": f"{2 ** ci[1]:.3f}" if semilog else f"{ci[1]:.3f}",
               "r2": f"{r2:.4f}", "ops_slope_or_base": ops_slope,
               "largest_size": ok[-1]["size"], "predicted_s": f"{pred:.4g}", "measured_s": f"{meas:.4g}",
               "relative_error": f"{(pred - meas) / meas:+.1%}", "dnf_predictions": ""}
        dnf = [r for r in rs if r["status"] == "DNF"]
        if dnf:
            preds = []
            for r in dnf:
                x = float(r["size"]) if semilog else math.log2(float(r["size"]))
                preds.append(f"size {r['size']}: about {2 ** (a + b * x):.3g} s")
            row["dnf_predictions"] = "; ".join(preds)
        out.append(row)
    return out


def _value(note):
    for part in note.split(";"):
        part = part.strip()
        if part.startswith("value "):
            return int(part.split()[1])
    return None


def comparisons(rows):
    # baseline quality and speed relative to the primary on identical inputs
    pairs = {"knapsack_vary_n": ("dp", "greedy_ratio"), "knapsack_vary_W": ("dp", "greedy_ratio"),
             "windows_value": ("weighted_dp", "value_first"), "windows_count": ("earliest_finish", "shortest_first"),
             "routes_master": ("dijkstra", "bellman_ford"), "routes_corridor": ("dijkstra", "bellman_ford"),
             "cable_master": ("kruskal", "prim_array"), "alarm_queue": ("heap", "sorted_list"),
             "knapsack_exhaustive": ("dp", "exhaustive")}
    out = []
    for exp, (p, b) in pairs.items():
        P = {r["size"]: r for r in rows if r["experiment"] == exp and r["algorithm"] == p}
        Bs = {r["size"]: r for r in rows if r["experiment"] == exp and r["algorithm"] == b}
        for size in P:
            if size not in Bs:
                continue
            pr, br = P[size], Bs[size]
            row = {"experiment": exp, "size": size, "primary": p, "baseline": b,
                   "primary_s": pr["time_s"], "baseline_s": br["time_s"] or br["status"], "baseline_time_ratio": "", "baseline_quality": ""}
            if pr["status"] == br["status"] == "OK" and float(pr["time_s"]) > 0:
                row["baseline_time_ratio"] = f"{float(br['time_s']) / float(pr['time_s']):.3g}"
            pv, bv = _value(pr["note"]), _value(br["note"])
            if pv is not None and bv is not None and pv:
                row["baseline_quality"] = f"{100 * bv / pv:.1f}%"
            out.append(row)
    return out


def write_csv(path, rows):
    if not rows:
        return
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def plots(rows, fits, outdir, hardware_line):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(outdir, exist_ok=True)
    fitd = {(f["experiment"], f["algorithm"]): f for f in fits}
    made = []
    colors = ["#1f5f8b", "#c8553d", "#3a7d44", "#8e6c8a"]
    for n, exp in enumerate(SIZE_LABEL, 1):
        rs = [r for r in rows if r["experiment"] == exp]
        if not rs:
            continue
        fig, ax = plt.subplots(figsize=(7, 4.6))
        algos = list(dict.fromkeys(r["algorithm"] for r in rs))
        for c, algo in zip(colors, algos):
            ok = [r for r in rs if r["algorithm"] == algo and r["status"] == "OK"]
            if not ok:
                continue
            x = [float(r["size"]) for r in ok]
            y = [float(r["time_s"]) for r in ok]
            e = [float(r["time_iqr_s"]) / 2 for r in ok]
            label = NAMES.get(algo, algo)
            f = fitd.get((exp, algo))
            if f:
                label += (f" (base {f['slope_or_base']})" if f["scale"] == "semi-log" else f" (slope {f['slope_or_base']})")
            ax.errorbar(x, y, yerr=e, marker="o", ms=4, lw=1.4, capsize=3, color=c, label=label)
            dnf = [r for r in rs if r["algorithm"] == algo and r["status"] == "DNF"]
            if dnf:
                ax.scatter([float(r["size"]) for r in dnf], [300] * len(dnf), marker="x", s=60, color=c,
                           label=f"{NAMES.get(algo, algo)}: DNF (> 300 s)")
        ax.set_yscale("log")
        if exp != "knapsack_exhaustive":
            ax.set_xscale("log", base=2)
        ax.set_xlabel(SIZE_LABEL[exp][0])
        ax.set_ylabel("median time per run (s), log scale")
        ax.grid(True, which="both", alpha=0.25)
        ax.legend(fontsize=8, loc="upper left")
        cap = (f"Figure {n}. {exp}: median of 5 runs after one warm-up; error bars show the interquartile range. "
               f"{hardware_line}")
        fig.text(0.01, 0.01, cap, fontsize=7, wrap=True, va="bottom")
        fig.tight_layout(rect=(0, 0.07, 1, 1))
        path = os.path.join(outdir, f"fig{n:02d}_{exp}.png")
        fig.savefig(path, dpi=160)
        plt.close(fig)
        made.append(path)
    return made


def analyse(results_dir, out=print):
    rows = read(os.path.join(results_dir, "results.csv"))
    fits = growth(rows)
    write_csv(os.path.join(results_dir, "growth_fits.csv"), fits)
    comps = comparisons(rows)
    write_csv(os.path.join(results_dir, "comparison_table.csv"), comps)
    hw = ""
    hp = os.path.join(results_dir, "hardware.txt")
    if os.path.exists(hp):
        lines = open(hp).read().splitlines()
        hw = f"Measured on {lines[0][5:]}, Python {lines[4][8:]}."
    made = plots(rows, fits, os.path.join(results_dir, "plots"), hw)
    out(f"Growth fits ({len(fits)}):")
    for f in fits:
        what = "base" if f["scale"] == "semi-log" else "slope"
        out(f"  {f['experiment']} / {f['algorithm']}: {what} {f['slope_or_base']} "
            f"(95% CI {f['ci95_low']} to {f['ci95_high']}), R^2 {f['r2']}, largest size predicted "
            f"{f['predicted_s']} s, measured {f['measured_s']} s ({f['relative_error']})"
            + (f"; DNF {f['dnf_predictions']}" if f["dnf_predictions"] else ""))
    out(f"Wrote growth_fits.csv, comparison_table.csv and {len(made)} plots in {os.path.relpath(results_dir)}")
