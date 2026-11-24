import csv
import json
import mimetypes
import os
import threading
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .. import alarms as D
from .. import cable as F
from .. import inventory as A
from .. import routes as B
from .. import scheduling as C
from ..campaign import DAYS, run_campaign, world_of
from ..loader import Store
from ..report_text import STUDY
from .layout import layout

HERE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(HERE, "static")
_local = threading.local()
_layouts = {}


class Bad(Exception):
    pass


def store(db):
    if getattr(_local, "store", None) is None:
        _local.store = Store(db)
    return _local.store


def load(db, cid):
    try:
        return store(db).load(cid)
    except KeyError as e:
        raise Bad(str(e).strip("'"))


def api_info(db, q, ctx):
    st = store(db)
    tiers = {t: len(st.case_ids(t)) for t in "SMLX"}
    return {"version": st.version, "tiers": tiers, "campaign_cases": ctx["campaign_cases"],
            "samples": {t: st.sample(t, 6, ctx["seed"]) for t in "SMLX"}, "seed": ctx["seed"],
            "studies": STUDY}


def api_cases(db, q, ctx):
    st = store(db)
    tier = q.get("tier", [""])[0]
    text = q.get("q", [""])[0].strip()
    rows = st.con.execute("SELECT case_id, tier, scenario FROM cases ORDER BY pos").fetchall()
    out = [r for r in rows if (not tier or r[1] == tier) and (not text or r[0].startswith(text))]
    return {"total": len(out), "cases": out[:300]}


def api_case(db, q, ctx):
    cid = q.get("id", [""])[0]
    c = load(db, cid)
    if cid not in _layouts:
        _layouts[cid] = layout(c.V, c.roads)
    return {"case_id": c.case_id, "tier": c.tier, "scenario": c.scenario, "study": STUDY[c.scenario],
            "V": c.V, "E": c.E, "capacity": c.capacity, "targets": c.targets, "crates": len(c.crates),
            "windows": len(c.windows), "alarms": len(c.alarms), "waves": [len(w) for w in c.waves],
            "pos": _layouts[cid][0], "tree": _layouts[cid][1], "types": "".join(c.types),
            "roads": [[r, u, v] for r, u, v, m, cab in c.roads],
            "window_spans": [[w[0], w[1], w[2]] for w in c.windows[:4000]]}


def api_campaign(db, q, ctx):
    c = load(db, q.get("id", [""])[0])
    t0 = time.perf_counter()
    res = run_campaign(c)
    res["seconds"] = round(time.perf_counter() - t0, 3)
    for d in res["days"]:
        d["blocked"] = d["blocked"][:5000]
    return res


def _many(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def _row(name, exact, fn, args, text):
    ops = {}
    t0 = time.perf_counter()
    out = fn(*args, ops)
    return {"name": name, "exact": exact, "seconds": time.perf_counter() - t0, "ops": ops, "result": text(out)}


def api_lab(db, q, ctx):
    c = load(db, q.get("id", [""])[0])
    try:
        day = int(q.get("day", ["1"])[0])
    except ValueError:
        raise Bad("day must be a number from 1 to 7")
    if not 1 <= day <= 7:
        raise Bad("day must be 1 to 7")
    d = DAYS[day - 1]
    blocked, minutes, pen = world_of(c, d)
    adj = B.build_adj(c.V, c.roads, blocked, minutes)
    dest = c.targets[d["dest"]]
    mods = []

    items = [(cid, w, v * d["values"].get(cat, 1)) for cid, cat, w, v, e, s in c.crates]
    load_text = lambda out: f"value {out[0]}, {_many(len(out[1]), 'crate')}"
    rows = [_row("Capacity DP", True, A.dp_knapsack, (items, c.capacity), load_text),
            _row("Value-per-kg greedy", False, A.greedy_ratio, (items, c.capacity), load_text)]
    if len(items) <= 22:
        rows.append(_row("Gray-code exhaustive", True, A.exhaustive, (items, c.capacity), load_text))
    mods.append({"key": "A", "title": "Relief inventory", "input": f"{len(items)} crates, capacity {c.capacity} kg", "rows": rows})

    cost_text = lambda out: "no route" if out[0][dest] is None else f"cost {out[0][dest]}"

    def fewest_text(out):
        hops, hp = out
        if hops[dest] < 0:
            return "no route"
        nodes, roads = B.path_to(hp, 0, dest)
        return f"cost {B.route_cost(nodes, roads, adj, pen)}, {_many(hops[dest], 'road')}"
    rows = [_row("Dijkstra (our heap)", True, B.dijkstra, (adj, pen, 0), cost_text),
            _row("Bellman-Ford", True, B.bellman_ford, (adj, pen, 0), cost_text),
            _row("Fewest roads (level by level)", False, B.bfs, (adj, 0), fewest_text)]
    mods.append({"key": "B", "title": "Route planning", "input": f"HQ to location {dest}, " + (f"{_many(len(blocked), 'road')} blocked" if blocked else "no roads blocked"), "rows": rows})

    wins = [w for w in c.windows if (w[0] + day) % 5 != 0]
    val_text = lambda out: f"value {out[0]}, {_many(len(out[1]), 'window')}"
    cnt_text = lambda out: _many(out[0], "window")
    rows = [_row("Weighted interval DP", True, C.max_value, (wins,), val_text),
            _row("Most valuable first", False, C.value_first, (wins,), val_text),
            _row("Earliest finish (count)", True, C.max_count, (wins,), cnt_text),
            _row("Shortest first (count)", False, C.shortest_first, (wins,), cnt_text)]
    mods.append({"key": "C", "title": "Rescue scheduling", "input": f"{_many(len(wins), 'window')} available today", "rows": rows})

    stream = list(c.alarms)
    if d["alarm"]:
        stream.append((max((a[0] for a in stream), default=0) + 1, 0, d["alarm"]))
    wait_text = lambda out: f"mean wait {D.wait_stats(out)['mean_wait']:.1f} ticks"
    rows = [_row("Binary heap", True, D.release_heap, (stream,), wait_text),
            _row("Sorted list", True, D.release_sorted_list, (stream,), wait_text)]
    mods.append({"key": "D", "title": "Emergency queue", "input": _many(len(stream), "alarm"), "rows": rows})

    cab_text = lambda out: f"cable {out[0]}, {_many(len(out[1]), 'road')}"
    rows = [_row("Kruskal + union-find", True, F.kruskal, (adj, c.roads, 0), cab_text),
            _row("Prim, key array", True, F.prim_array, (adj, c.roads, 0), cab_text)]
    mods.append({"key": "F", "title": "Network planning", "input": "part of today's map reachable from the HQ", "rows": rows})
    return {"day": day, "event": d["event"], "destination": dest, "modules": mods}


def api_results(db, q, ctx):
    rd = ctx["results"]
    out = {"fits": [], "comparison": [], "plots": [], "hardware": []}
    for name, key in (("growth_fits.csv", "fits"), ("comparison_table.csv", "comparison")):
        p = os.path.join(rd, name)
        if os.path.exists(p):
            with open(p, newline="") as f:
                out[key] = list(csv.DictReader(f))
    pd = os.path.join(rd, "plots")
    if os.path.isdir(pd):
        out["plots"] = sorted(f for f in os.listdir(pd) if f.endswith(".png"))
    hp = os.path.join(rd, "hardware.txt")
    if os.path.exists(hp):
        out["hardware"] = open(hp).read().splitlines()
    return out


ROUTES = {"/api/info": api_info, "/api/cases": api_cases, "/api/case": api_case,
          "/api/campaign": api_campaign, "/api/lab": api_lab, "/api/results": api_results}


def make_handler(db, ctx):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, code, body, ctype):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            u = urlparse(self.path)
            if u.path in ROUTES:
                try:
                    data = ROUTES[u.path](db, parse_qs(u.query), ctx)
                    self.send(200, json.dumps(data).encode(), "application/json")
                except Bad as e:
                    self.send(400, json.dumps({"error": str(e)}).encode(), "application/json")
                except Exception as e:
                    traceback.print_exc()
                    self.send(500, json.dumps({"error": f"{type(e).__name__}: {e}"}).encode(), "application/json")
                return
            if u.path.startswith("/plots/"):
                path = os.path.join(ctx["results"], "plots", os.path.basename(u.path))
            else:
                name = "index.html" if u.path in ("/", "") else os.path.basename(u.path)
                path = os.path.join(STATIC, name)
            if not os.path.isfile(path):
                self.send(404, b"not found", "text/plain")
                return
            ctype = mimetypes.guess_type(path)[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype.endswith("javascript"):
                ctype += "; charset=utf-8"
            with open(path, "rb") as f:
                self.send(200, f.read(), ctype)
    return H


def serve(db, results_dir, campaign_cases, seed, port=8765, open_browser=True):
    Store(db)   # fail early with a clear message if the store is missing
    ctx = {"results": results_dir, "campaign_cases": campaign_cases, "seed": seed}
    httpd = ThreadingHTTPServer(("127.0.0.1", port), make_handler(db, ctx))
    url = f"http://127.0.0.1:{port}/"
    print(f"LIFELINE interface running at {url}  (press Ctrl+C to stop)")
    if open_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped")
