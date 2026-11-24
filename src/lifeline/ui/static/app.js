"use strict";

const $ = (s, el = document) => el.querySelector(s);
const fmt = (x) => (x === null || x === undefined ? "–" : Number(x).toLocaleString("en-US"));
const ms = (s) => (s < 0.001 ? (s * 1e6).toFixed(0) + " µs" : s < 1 ? (s * 1e3).toFixed(1) + " ms" : s.toFixed(2) + " s");
const many = (n, word) => `${fmt(n)} ${word}${n === 1 ? "" : "s"}`;
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

const state = { info: null, tier: "", q: "", caseId: null, caseData: null, campaign: null, day: 1, tab: "campaign", labDay: 1, showFewest: true, view: null };

const GLYPHS = {
  "Normal": '<circle cx="12" cy="12" r="4.5"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1"/>',
  "Storm": '<path d="M7 16a4.5 4.5 0 1 1 1.2-8.8A5.5 5.5 0 0 1 18.6 9 3.6 3.6 0 0 1 18 16"/><path d="M12.5 13l-2 4h3l-2 4"/>',
  "Food shortage": '<path d="M4 11h16a8 8 0 0 1-16 0z"/><path d="M8 7c0-1.5 1-2 1-3.5M12 7c0-1.5 1-2 1-3.5M16 7c0-1.5 1-2 1-3.5"/>',
  "Dangerous area": '<path d="M12 3l9.5 17h-19z"/><path d="M12 10v4.5M12 17.2v.3"/>',
  "Medical emergency": '<rect x="3.5" y="3.5" width="17" height="17" rx="3"/><path d="M12 8v8M8 12h8"/>',
  "Flood": '<path d="M2.5 9c2.4 0 2.4-2 4.7-2s2.4 2 4.8 2 2.4-2 4.8-2 2.4 2 4.7 2M2.5 14c2.4 0 2.4-2 4.7-2s2.4 2 4.8 2 2.4-2 4.8-2 2.4 2 4.7 2M2.5 19c2.4 0 2.4-2 4.7-2s2.4 2 4.8 2 2.4-2 4.8-2 2.4 2 4.7 2"/>',
  "Evacuation": '<path d="M4 12h13M13 7l5 5-5 5"/><path d="M20.5 4v16"/>',
};
const glyph = (ev) => `<svg class="glyph" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">${GLYPHS[ev] || ""}</svg>`;

async function api(path) {
  const r = await fetch(path);
  let j;
  try { j = await r.json(); } catch (e) { throw new Error(`The server sent an unreadable answer (${r.status}).`); }
  if (!r.ok) throw new Error(j.error || r.statusText);
  return j;
}

function errorBox(msg) {
  return `<div class="error"><b>Something went wrong.</b> ${esc(msg)}</div>`;
}

/* ---------------- sidebar ---------------- */

async function init() {
  try {
    state.info = await api("/api/info");
  } catch (e) {
    $("#main").innerHTML = `<div class="wrap">${errorBox(e.message + " Is the server running (python main.py ui)?")}</div>`;
    return;
  }
  const i = state.info;
  const total = Object.values(i.tiers).reduce((a, b) => a + b, 0);
  $("#chips").innerHTML = `<span class="chip">${esc(i.version)}</span><span class="chip">${fmt(total)} cases</span><span class="chip">Group 4 · seed ${i.seed}</span>`;
  $("#quick").innerHTML = i.campaign_cases.map((c) => `<button data-id="${c}">${c}</button>`).join("");
  $("#quick").onclick = (e) => { const b = e.target.closest("button"); if (b) selectCase(b.dataset.id); };
  $("#tiers").onclick = (e) => {
    const b = e.target.closest("button"); if (!b) return;
    [...$("#tiers").children].forEach((x) => x.classList.toggle("on", x === b));
    state.tier = b.dataset.t; loadList();
  };
  let timer;
  $("#search").oninput = (e) => { clearTimeout(timer); timer = setTimeout(() => { state.q = e.target.value.trim(); loadList(); }, 150); };
  $("#search").onkeydown = (e) => { if (e.key === "Enter" && state.q) selectCase(state.q); };
  $("#list").onclick = (e) => { const b = e.target.closest(".case-row"); if (b) selectCase(b.dataset.id); };
  loadList();
  renderWelcome();
}

async function loadList() {
  try {
    const r = await api(`/api/cases?tier=${state.tier}&q=${encodeURIComponent(state.q)}`);
    const studies = state.info.studies;
    $("#list").innerHTML = `<div class="count">${many(r.total, "case")}${r.total > r.cases.length ? `, first ${r.cases.length} shown` : ""}</div>` +
      r.cases.map(([id, t, s]) => `<button class="case-row ${id === state.caseId ? "on" : ""}" data-id="${id}"><span class="id">${id}</span><span class="tier ${t}">${t}</span><span class="study">${esc(studies[s])}</span></button>`).join("");
  } catch (e) {
    $("#list").innerHTML = errorBox(e.message);
  }
}

function renderWelcome() {
  $("#main").innerHTML = `<div class="empty"><div>
    <svg width="64" height="64" viewBox="0 0 32 32"><circle cx="16" cy="16" r="11" fill="none" stroke="#f3a93c" stroke-width="5" stroke-dasharray="8.6 8.6" transform="rotate(-22 16 16)"/><circle cx="16" cy="16" r="5.5" fill="none" stroke="#dbe5e8" stroke-width="1.5"/></svg>
    <h2>Choose a disaster sector</h2>
    <p>Pick one of our six campaign cases on the left, or search any of the ${fmt(Object.values(state.info.tiers).reduce((a, b) => a + b, 0))} cases of the master dataset. The engine then plays the seven-day campaign: route, truck load, rescue windows, alarm queue and cable, each checked against its constraints.</p>
    <div class="quick" style="justify-content:center">${state.info.campaign_cases.map((c) => `<button onclick="selectCase('${c}')">${c}</button>`).join("")}</div>
  </div></div>`;
}

/* ---------------- case ---------------- */

async function selectCase(id) {
  state.caseId = id; state.campaign = null; state.day = 1; state.view = null;
  document.querySelectorAll(".case-row").forEach((b) => b.classList.toggle("on", b.dataset.id === id));
  $("#main").innerHTML = `<div class="wrap"><div class="busy"><div class="spin"></div>Loading case ${esc(id)}…</div></div>`;
  try {
    state.caseData = await api(`/api/case?id=${encodeURIComponent(id)}`);
  } catch (e) {
    $("#main").innerHTML = `<div class="wrap">${errorBox(e.message)}</div>`;
    return;
  }
  renderCase();
  if (state.tab === "campaign") runCampaign();
  else if (state.tab === "lab") runLab(state.labDay);
  else renderResults();
}

function renderCase() {
  const c = state.caseData;
  const trap = { 46: "dock-order trap", 47: "best-looking-crate trap", 48: "shortest-looks-cheapest trap", 49: "near-miss trap" }[+c.case_id.split("-")[1]];
  $("#main").innerHTML = `<div class="wrap">
    <div class="case-head"><h1>Case <span class="num">${esc(c.case_id)}</span><small>${esc(c.study)} · tier ${c.tier}${c.tier === "X" && trap ? " · " + trap : ""}</small></h1></div>
    <div class="stats">
      ${stat(c.V, "locations")}${stat(c.E, "roads")}${stat(c.crates, `crates · truck ${fmt(c.capacity)} kg`)}
      ${stat(c.windows, "rescue windows")}${stat(c.alarms, "alarms")}${stat(c.waves.length, `waves · ${c.waves.join(" / ")} roads`)}
    </div>
    <div class="tabs" id="tabs">
      <button data-tab="campaign">Seven-day campaign</button><button data-tab="lab">Algorithm lab</button><button data-tab="results">Experiments</button>
    </div>
    <div id="body"></div></div>`;
  $("#tabs").onclick = (e) => {
    const b = e.target.closest("button"); if (!b) return;
    state.tab = b.dataset.tab; markTabs();
    if (state.tab === "campaign") (state.campaign ? renderCampaign() : runCampaign());
    else if (state.tab === "lab") runLab(state.labDay);
    else renderResults();
  };
  markTabs();
}

const stat = (v, k) => `<div class="stat"><div class="v">${fmt(v)}</div><div class="k">${k}</div></div>`;
function markTabs() { document.querySelectorAll("#tabs button").forEach((b) => b.classList.toggle("on", b.dataset.tab === state.tab)); }
function busy(msg) { $("#body").innerHTML = `<div class="busy"><div class="spin"></div><span id="busymsg">${esc(msg)}</span></div>`; }

/* ---------------- campaign ---------------- */

async function runCampaign() {
  const id = state.caseId;
  busy("Playing seven days: routes, loads, windows, alarms and cable…");
  const t0 = performance.now();
  const tick = setInterval(() => { const m = $("#busymsg"); if (m) m.textContent = `Playing seven days… ${((performance.now() - t0) / 1000).toFixed(1)} s`; }, 200);
  try {
    const res = await api(`/api/campaign?id=${encodeURIComponent(id)}`);
    if (id !== state.caseId) return;
    state.campaign = res;
  } catch (e) {
    $("#body").innerHTML = errorBox(e.message);
    return;
  } finally { clearInterval(tick); }
  renderCampaign();
}

function renderCampaign() {
  const r = state.campaign;
  if (r.refused && r.refused.length) {
    $("#body").innerHTML = `<div class="error"><b>The validation layer refused this case.</b> The modules were not run, because:<ul class="problems">${r.refused.map((p) => `<li>${esc(p)}</li>`).join("")}</ul></div>`;
    return;
  }
  $("#body").innerHTML = `
    <div class="days" id="days">${r.days.map(dayCard).join("")}</div>
    <div class="grid">
      <div class="panel"><h2>Today's map <span class="tag note" id="maptag"></span></h2>
        <div class="map" id="map"><div class="map-tools"><button id="fewest" class="${state.showFewest ? "on" : ""}">Fewest-roads route</button><button id="reset">Reset view</button></div></div>
        <div class="legend"><span><i style="border-color:var(--amber)"></i>cheapest route (out)</span><span><i style="border-color:var(--amber);border-top-style:dashed"></i>return</span><span><i style="border-color:var(--teal);border-top-style:dotted"></i>fewest roads</span><span><i style="border-color:var(--coral);border-top-style:dashed"></i>blocked road</span><span><i style="border-color:#5a7782"></i>open road</span>
          <span><b style="color:#f3a93c">●</b> depot</span><span><b style="color:#9fd6cf">●</b> shelter</span><span><b style="color:#ee8a7a">●</b> hospital</span><span><b style="color:#6f8790">●</b> junction</span><span><b style="color:#33444c">●</b> cut off today</span><span>scroll to zoom, drag to move</span></div>
        <div class="route-note" id="routenote"></div>
      </div>
      <div class="col" id="side"></div>
    </div>
    <div class="totals" id="totals"></div>`;
  $("#days").onclick = (e) => { const b = e.target.closest(".day"); if (b) { state.day = +b.dataset.day; state.view = null; markDays(); renderDay(); } };
  $("#fewest").onclick = (e) => { state.showFewest = !state.showFewest; e.target.classList.toggle("on", state.showFewest); drawMap(); };
  $("#reset").onclick = () => { state.view = null; drawMap(); };
  setupPanZoom();
  markDays();
  renderDay();
  renderTotals();
}

function dayCard(d) {
  const trip = d.route ? `<b>${fmt(d.route.cost)}</b> route cost` : `<b>skipped</b> no route`;
  return `<button class="day ${d.route ? "" : "skip"}" data-day="${d.day}">${glyph(d.event)}<div class="n">DAY ${d.day}</div><div class="ev">${esc(d.event)}</div><div class="st">${trip}</div><div class="st">${d.blocked.length ? many(d.blocked.length, "road") + " blocked" : "all roads open"}</div></button>`;
}
function markDays() { document.querySelectorAll(".day").forEach((b) => b.classList.toggle("on", +b.dataset.day === state.day)); }

function renderDay() {
  const d = state.campaign.days[state.day - 1];
  const c = state.caseData;
  $("#maptag").textContent = `destination ${d.destination} · ${fmt(d.reachable)} of ${fmt(c.V)} reachable`;
  const r = d.route;
  $("#routenote").innerHTML = r
    ? `${d.trip === "one-way" ? "One-way trip" : "Round trip"}: cost <b>${fmt(r.cost)}</b> over ${many(r.nodes.length - 1, "road")} out. The fewest-roads route would cost <b>${fmt(r.fewest_cost)}</b>${r.fewest_cost > r.cost ? ` (${((r.fewest_cost / r.cost - 1) * 100).toFixed(0)}% more)` : ""}.`
    : `<span style="color:var(--coral)">Trip skipped:</span> location ${d.destination} cannot be reached from the HQ on today's map, so the truck stays at the depot.`;
  drawMap();

  const ld = d.load;
  const loadHtml = ld && ld.stock_before === 0
    ? `<p class="note">The depot is empty: every crate was delivered on earlier days.</p>`
    : ld
    ? `<div class="kv"><span>Crates loaded</span><span>${fmt(ld.crates)} of ${fmt(ld.stock_before)}</span><span>Weight</span><span>${fmt(ld.weight)} / ${fmt(state.campaign.capacity)} kg</span></div>
       <div class="bar" style="margin:8px 0 12px"><span style="width:${Math.min(100, (100 * ld.weight) / state.campaign.capacity)}%;background:var(--amber)"></span></div>
       ${cmpRows([["Capacity DP", ld.value, "var(--teal)"], ["Value-per-kg greedy", ld.greedy_value, "var(--slate)"]])}`
    : `<p class="note">${d.day === 7 ? "Evacuation day: no loading." : "No trip today, so nothing is loaded."}</p>`;
  const w = d.windows;
  const al = d.alarms;
  $("#side").innerHTML = `
    <div class="panel"><h2>Truck load ${valueTag(d)}</h2>${loadHtml}</div>
    <div class="panel"><h2>Rescue windows <span class="tag note">${fmt(w.staffed)} staffed of ${fmt(w.available)}</span></h2>
      <canvas class="chart" id="wchart" height="150"></canvas>
      ${cmpRows([["Weighted interval DP", w.value, "var(--teal)"], ["Most valuable first", w.baseline_value, "var(--slate)"]])}
      <p class="note" style="margin:6px 0 0">At most ${fmt(w.max_count)} windows fit together (earliest-finish rule). Windows with id + ${d.day} divisible by 5 are unavailable today.</p></div>
    <div class="panel"><h2>Alarm queue <span class="tag note">${fmt(al.released)} released${al.extra ? ` · extra priority ${al.extra}` : ""}</span></h2>
      <canvas class="chart" id="qchart" height="150"></canvas>
      <div class="kv" style="margin-top:8px"><span>Mean wait</span><span>${al.mean_wait.toFixed(1)} ticks</span><span>Priority 9–10 mean wait</span><span>${al.urgent_mean_wait.toFixed(1)} ticks</span><span>Longest wait</span><span>${fmt(al.max_wait)} ticks</span></div></div>
    <div class="panel"><h2>Cable layout</h2><div class="kv"><span>Roads used</span><span>${fmt(d.cable.roads)}</span><span>Locations linked</span><span>${fmt(d.cable.locations)}</span><span>Total cable cost</span><span>${fmt(d.cable.total)}</span></div></div>
    <div class="panel"><h2>Constraints checked</h2>
      <div class="checks">${["route", "load", "windows", "alarms", "cable"].map((k) => checkPill(k, d)).join("")}</div>
      ${d.problems.length ? `<ul class="problems">${d.problems.map((p) => `<li>${esc(p)}</li>`).join("")}</ul>` : ""}</div>`;
  drawWindows(d);
  drawQueue(d);
}

function valueTag(d) {
  const m = { 2: "tools ×2", 3: "food ×2", 5: "medicine ×3" }[d.day];
  return m ? `<span class="tag note">${m} today</span>` : "";
}

function checkPill(k, d) {
  const ran = d.checks.includes(k);
  if (!ran) return `<span class="check" style="opacity:.45">${k}: not needed</span>`;
  const bad = d.problems.some((p) => p.toLowerCase().includes(k.slice(0, 4)));
  return `<span class="check ${bad ? "bad" : ""}">${bad ? "✕" : "✓"} ${k}</span>`;
}

function cmpRows(rows) {
  const max = Math.max(1, ...rows.map((r) => r[1] || 0));
  return rows.map(([who, v, col]) => `<div class="cmp"><span class="who">${who}</span><div class="bar"><span style="width:${(100 * (v || 0)) / max}%;background:${col}"></span></div><span class="val">${fmt(v)}</span></div>`).join("");
}

function renderTotals() {
  const t = state.campaign.total;
  const times = {};
  state.campaign.days.forEach((d) => Object.entries(d.time).forEach(([k, v]) => (times[k] = (times[k] || 0) + v)));
  const pairs = [["Route", "route_dijkstra", "Dijkstra", "route_bellman_ford", "Bellman-Ford"], ["Load", "load_dp", "Capacity DP", "load_greedy", "Greedy"],
    ["Windows", "windows_dp", "Interval DP", "windows_value_first", "Value first"], ["Alarms", "alarms_heap", "Heap", "alarms_sorted_list", "Sorted list"],
    ["Cable", "cable_kruskal", "Kruskal", "cable_prim", "Prim array"]];
  $("#totals").innerHTML = `
    <div class="panel"><h2>Week totals: ours against the rule of thumb</h2>
      <p class="note" style="margin:0 0 6px">Route cost (lower is better), ${t.trips} of 7 trips made</p>
      ${cmpRows([["Cheapest routes", t.route_cost, "var(--teal)"], ["Fewest-roads routes", t.fewest_route_cost, "var(--slate)"]])}
      <p class="note" style="margin:10px 0 6px">Load value</p>
      ${cmpRows([["Capacity DP", t.load_value, "var(--teal)"], ["Value-per-kg greedy", t.greedy_load_value, "var(--slate)"]])}
      <p class="note" style="margin:10px 0 6px">Window value</p>
      ${cmpRows([["Weighted interval DP", t.window_value, "var(--teal)"], ["Most valuable first", t.baseline_window_value, "var(--slate)"]])}</div>
    <div class="panel"><h2>Time over seven days</h2><table class="t tt"><tr><th>Module</th><th>Ours</th><th>Baseline</th></tr>
      ${pairs.map(([m, a, an, b, bn]) => `<tr><td>${m}</td><td>${an}<span class="tm">${ms(times[a] || 0)}</span></td><td>${bn}<span class="tm">${ms(times[b] || 0)}</span></td></tr>`).join("")}</table>
      <p class="note">Whole campaign in ${state.campaign.seconds} s on this computer.</p></div>
    <div class="panel"><h2>Checks over the week</h2>
      <div style="font:600 34px var(--mono);color:${t.problems ? "var(--coral)" : "var(--green)"}">${t.problems ? t.problems + " problems" : "0 problems"}</div>
      <p class="note">Every day the validation layer checks that routes use only open roads, loads fit the truck, staffed windows are compatible, each tick releases the most urgent alarm and the cable links every reachable location.</p></div>`;
}

/* ---------------- map ---------------- */

function mapBox() {
  const el = $("#map");
  return { w: el.clientWidth || 800, h: el.clientHeight || 520 };
}

function mapPoints() {
  const { w, h } = mapBox();
  const pad = 26;
  return state.caseData.pos.map(([x, y]) => [pad + x * (w - 2 * pad), pad + y * (h - 2 * pad)]);
}

// opening view: the part of the map reachable today, so a small reachable area is not lost in a big map
function homeView() {
  const { w, h } = mapBox();
  const c = state.caseData;
  const d = state.campaign.days[state.day - 1];
  const reach = reachableSet(c, new Set(d.blocked));
  if (reach.size > 0.6 * c.V) return { x: 0, y: 0, w, h };
  const P = mapPoints();
  const pts = [...reach, d.destination].map((i) => P[i]);
  let x0 = Math.min(...pts.map((p) => p[0])), x1 = Math.max(...pts.map((p) => p[0]));
  let y0 = Math.min(...pts.map((p) => p[1])), y1 = Math.max(...pts.map((p) => p[1]));
  const m = 40;
  let vw = Math.max(x1 - x0 + 2 * m, w / 12), vh = Math.max(y1 - y0 + 2 * m, h / 12);
  if (vw / vh > w / h) vh = (vw * h) / w; else vw = (vh * w) / h;
  return { x: (x0 + x1) / 2 - vw / 2, y: (y0 + y1) / 2 - vh / 2, w: vw, h: vh };
}

function drawMap() {
  const c = state.caseData;
  const d = state.campaign.days[state.day - 1];
  const { w, h } = mapBox();
  const P = mapPoints();
  const blocked = new Set(d.blocked);
  const reach = reachableSet(c, blocked);
  const view = state.view || homeView();
  const sw = Math.max(0.05, view.w / w);
  const ds = Math.pow(sw, 0.7);
  const tree = new Set(c.tree);
  let open = "", cross = "", shut = "";
  for (const [r, u, v] of c.roads) {
    const seg = `M${P[u][0].toFixed(1)} ${P[u][1].toFixed(1)}L${P[v][0].toFixed(1)} ${P[v][1].toFixed(1)}`;
    if (blocked.has(r)) shut += seg; else if (tree.has(r)) open += seg; else cross += seg;
  }
  const line = (nodes) => nodes ? nodes.map((n, i) => `${i ? "L" : "M"}${P[n][0].toFixed(1)} ${P[n][1].toFixed(1)}`).join("") : "";
  const big = c.V > 600;
  const dots = c.pos.map((_, i) => {
    const t = c.types[i];
    const col = !reach.has(i) ? "#33444c" : t === "H" ? "#ee8a7a" : t === "S" ? "#9fd6cf" : t === "D" ? "#f3a93c" : "#6f8790";
    return `<circle cx="${P[i][0].toFixed(1)}" cy="${P[i][1].toFixed(1)}" r="${((big ? 1.3 : t === "J" ? 2.4 : 3.4) * ds).toFixed(2)}" fill="${col}"/>`;
  }).join("");
  const r = d.route;
  const mark = (n, label, col) => `<g transform="translate(${P[n][0].toFixed(1)} ${P[n][1].toFixed(1)}) scale(${sw.toFixed(3)})"><circle r="9" fill="none" stroke="${col}" stroke-width="2"/><circle r="3.5" fill="${col}"/><text x="13" y="4" fill="${col}" font-size="12" font-family="ui-monospace,monospace" stroke="#0d1316" stroke-width="3" paint-order="stroke">${label}</text></g>`;
  $("#map").querySelector("svg")?.remove();
  $("#map").insertAdjacentHTML("afterbegin", `<svg viewBox="${view.x} ${view.y} ${view.w} ${view.h}" preserveAspectRatio="xMidYMid meet">
    <path d="${cross}" stroke="#3d5560" stroke-width="${(big ? 0.5 : 1) * sw}" fill="none" opacity=".45"/>
    <path d="${open}" stroke="#5a7782" stroke-width="${(big ? 0.8 : 1.4) * sw}" fill="none"/>
    <path d="${shut}" stroke="#ee6b57" stroke-width="${1.6 * sw}" stroke-dasharray="${4 * sw} ${3 * sw}" fill="none" opacity=".85"/>
    ${dots}
    ${r && state.showFewest ? `<path d="${line(r.fewest_nodes)}" stroke="#4fcfc0" stroke-width="${2.4 * sw}" stroke-dasharray="${1 * sw} ${4 * sw}" stroke-linecap="round" fill="none"/>` : ""}
    ${r && r.back_nodes ? `<path d="${line(r.back_nodes)}" stroke="#f3a93c" stroke-width="${2 * sw}" stroke-dasharray="${7 * sw} ${5 * sw}" fill="none" opacity=".75"/>` : ""}
    ${r ? `<path d="${line(r.nodes)}" stroke="#f3a93c" stroke-width="${3.2 * sw}" stroke-linejoin="round" stroke-linecap="round" fill="none"/>` : ""}
    ${mark(0, "HQ", "#f3a93c")}${mark(d.destination, String(d.destination), r ? "#dbe5e8" : "#ee6b57")}
  </svg>`);
}

function reachableSet(c, blocked) {
  const adj = Array.from({ length: c.V }, () => []);
  for (const [r, u, v] of c.roads) if (!blocked.has(r)) { adj[u].push(v); adj[v].push(u); }
  const seen = new Set([0]); const q = [0];
  while (q.length) { const u = q.pop(); for (const v of adj[u]) if (!seen.has(v)) { seen.add(v); q.push(v); } }
  return seen;
}

function setupPanZoom() {
  const el = $("#map");
  let drag = null;
  el.addEventListener("wheel", (e) => {
    e.preventDefault();
    const { w, h } = mapBox();
    const v = state.view || homeView();
    const k = e.deltaY < 0 ? 0.8 : 1.25;
    const rect = el.getBoundingClientRect();
    const px = v.x + ((e.clientX - rect.left) / rect.width) * v.w;
    const py = v.y + ((e.clientY - rect.top) / rect.height) * v.h;
    const nw = Math.min(w * 1.5, Math.max(w / 40, v.w * k));
    const nh = (nw / v.w) * v.h;
    state.view = { x: px - ((px - v.x) * nw) / v.w, y: py - ((py - v.y) * nh) / v.h, w: nw, h: nh };
    drawMap();
  }, { passive: false });
  el.addEventListener("mousedown", (e) => { if (e.target.closest("button")) return; drag = { x: e.clientX, y: e.clientY, v: state.view || homeView() }; });
  window.addEventListener("mouseup", () => (drag = null));
  window.addEventListener("mousemove", (e) => {
    if (!drag) return;
    const rect = el.getBoundingClientRect();
    const dx = ((e.clientX - drag.x) / rect.width) * drag.v.w;
    const dy = ((e.clientY - drag.y) / rect.height) * drag.v.h;
    state.view = { ...drag.v, x: drag.v.x - dx, y: drag.v.y - dy };
    drawMap();
  });
}

/* ---------------- charts ---------------- */

function canvas(id) {
  const cv = $(id);
  const dpr = window.devicePixelRatio || 1;
  const w = cv.clientWidth, h = cv.clientHeight;
  cv.width = w * dpr; cv.height = h * dpr;
  const g = cv.getContext("2d");
  g.scale(dpr, dpr);
  g.font = "11px ui-monospace, monospace";
  return { g, w, h };
}

function axis(g, x0, y0, x1, y1, ticks, label) {
  g.strokeStyle = "#2f434d"; g.fillStyle = "#8a9ca3"; g.lineWidth = 1;
  g.beginPath(); g.moveTo(x0, y1); g.lineTo(x1, y1); g.stroke();
  for (const [x, t] of ticks) {
    const tw = g.measureText(t).width;
    g.fillText(t, Math.min(Math.max(x - tw / 2, x0), x1 - tw), y1 + 14);
    g.beginPath(); g.moveTo(x, y1); g.lineTo(x, y1 + 3); g.stroke();
  }
  g.fillStyle = "#5d6f77"; g.fillText(label, x1 - g.measureText(label).width, y0 + 9);
}

function drawWindows(d) {
  const { g, w, h } = canvas("#wchart");
  const spans = state.caseData.window_spans.filter(([id]) => (id + d.day) % 5 !== 0);
  const lo = Math.min(0, ...spans.map((s) => s[1])), hi = Math.max(1440, ...spans.map((s) => s[2]));
  const X = (t) => 12 + ((t - lo) / (hi - lo)) * (w - 24);
  const by = new Map(spans.map((s) => [s[0], s]));
  const lanes = [["available (brighter = more open)", spans.map((s) => s[0]), "#8a9ca3", 22, 10],
                 ["ours: weighted interval DP", d.windows.chosen, "#4fcfc0", 56, 13],
                 ["baseline: most valuable first", d.windows.baseline_chosen, "#8f97c2", 90, 13]];
  // coverage: how many available windows are open at each pixel column
  const cols = Math.max(1, Math.floor(w - 24));
  const cover = new Array(cols + 1).fill(0);
  for (const s of spans) {
    const a = Math.max(0, Math.floor(X(s[1]) - 12)), z = Math.min(cols, Math.ceil(X(s[2]) - 12));
    cover[a] += 1; cover[z] -= 1;
  }
  let run = 0, peak = 1;
  const level = cover.map((x) => (run += x));
  level.forEach((x) => (peak = Math.max(peak, x)));
  for (const [name, ids, col, y, bh] of lanes) {
    g.fillStyle = "#5d6f77"; g.fillText(name, 12, y - 4);
    g.fillStyle = col;
    if (name.startsWith("available")) {
      for (let i = 0; i < cols; i++) { if (level[i]) { g.globalAlpha = 0.15 + 0.85 * (level[i] / peak); g.fillRect(12 + i, y, 1, bh); } }
      g.globalAlpha = 1;
      g.fillStyle = "#5d6f77"; g.fillText(`up to ${peak} open at once`, w - 12 - g.measureText(`up to ${peak} open at once`).width, y - 4);
      continue;
    }
    for (const id of ids) { const s = by.get(id); if (s) g.fillRect(X(s[1]), y, Math.max(1, X(s[2]) - X(s[1]) - 1), bh); }
  }
  const ticks = [];
  const step = hi - lo > 2000 ? 480 : 240;
  for (let t = Math.ceil(lo / step) * step; t <= hi; t += step) ticks.push([X(t), String(Math.floor(t / 60)).padStart(2, "0") + ":00"]);
  axis(g, 12, 0, w - 12, h - 24, ticks, "");
}

function drawQueue(d) {
  const { g, w, h } = canvas("#qchart");
  const pts = d.alarms.curve;
  if (!pts.length) { g.fillStyle = "#8a9ca3"; g.fillText("no alarms", 10, 20); return; }
  const tmax = pts[pts.length - 1][0] || 1, qmax = Math.max(1, ...pts.map((p) => p[1]));
  const X = (t) => 44 + (t / tmax) * (w - 54), Y = (q) => h - 24 - (q / qmax) * (h - 40);
  g.beginPath(); g.moveTo(X(0), Y(0));
  for (const [t, q] of pts) g.lineTo(X(t), Y(q));
  g.lineTo(X(tmax), Y(0)); g.closePath();
  g.fillStyle = "rgba(243,169,60,0.18)"; g.fill();
  g.beginPath(); pts.forEach(([t, q], i) => (i ? g.lineTo(X(t), Y(q)) : g.moveTo(X(t), Y(q))));
  g.strokeStyle = "#f3a93c"; g.lineWidth = 1.5; g.stroke();
  g.fillStyle = "#8a9ca3"; g.fillText(fmt(qmax), 4, Y(qmax) + 4); g.fillText("0", 30, Y(0) + 4);
  const ticks = [0, 0.5, 1].map((f) => [X(f * tmax), fmt(Math.round(f * tmax))]);
  axis(g, 44, 0, w - 10, h - 24, ticks, "waiting alarms (tick on the axis)");
}

/* ---------------- lab ---------------- */

async function runLab(day) {
  state.labDay = day;
  const id = state.caseId;
  $("#body").innerHTML = `<div class="daypick" id="daypick"><span class="label" style="margin-right:6px">World of day</span>${[1, 2, 3, 4, 5, 6, 7].map((n) => `<button class="btn ${n === day ? "on" : ""}" data-d="${n}">${n}</button>`).join("")}</div><div id="labout"></div>`;
  $("#daypick").onclick = (e) => { const b = e.target.closest("button"); if (b) runLab(+b.dataset.d); };
  $("#labout").innerHTML = `<div class="busy"><div class="spin"></div>Running every algorithm and its baseline on the world of day ${day}…</div>`;
  let r;
  try { r = await api(`/api/lab?id=${encodeURIComponent(id)}&day=${day}`); } catch (e) { $("#labout").innerHTML = errorBox(e.message); return; }
  if (id !== state.caseId || state.tab !== "lab") return;
  $("#labout").innerHTML = `<p class="note" style="margin-top:0">Day ${r.day}: ${esc(r.event)}. Same input for every algorithm of a module; times are one run on this computer, operation counts as defined in the README.</p>
    <div class="mods">${r.modules.map((m) => `<div class="panel mod"><h2><span class="tier">${m.key}</span>${esc(m.title)}</h2><div class="inp">${esc(m.input)}</div>
      <table class="t"><tr><th>Algorithm</th><th>Result</th><th>Time</th></tr>
      ${m.rows.map((x) => `<tr><td>${esc(x.name)} <span class="pill ${x.exact ? "exact" : "rule"}">${x.exact ? "exact" : "rule of thumb"}</span><div class="ops">${esc(Object.entries(x.ops).map(([k, v]) => k.replace(/^pre_/, "sort_").replace(/_/g, " ") + " " + fmt(v)).join(" · "))}</div></td><td>${esc(x.result)}</td><td class="n">${ms(x.seconds)}</td></tr>`).join("")}
      </table></div>`).join("")}</div>`;
}

/* ---------------- results ---------------- */

async function renderResults() {
  $("#body").innerHTML = `<div class="busy"><div class="spin"></div>Reading results…</div>`;
  let r;
  try { r = await api("/api/results"); } catch (e) { $("#body").innerHTML = errorBox(e.message); return; }
  if (!r.fits.length && !r.plots.length) {
    $("#body").innerHTML = `<div class="panel"><h2>No experiment results yet</h2><p class="note">Run <span class="num">python main.py experiments</span> and then <span class="num">python main.py analyse</span>. The growth fits and plots then appear here.</p></div>`;
    return;
  }
  $("#body").innerHTML = `
    <div class="panel"><h2>Measured on</h2><p class="note" style="margin:0">${r.hardware.map(esc).join(" · ")}</p></div>
    <div class="panel" style="margin-top:12px"><h2>Growth fits</h2><table class="t"><tr><th>Experiment</th><th>Algorithm</th><th>Fit</th><th>Slope / base</th><th>95% CI</th><th>R²</th><th>Largest size: predicted / measured</th></tr>
      ${r.fits.map((f) => `<tr><td>${esc(f.experiment)}</td><td>${esc(f.algorithm)}</td><td>${f.scale}</td><td class="n">${f.slope_or_base}</td><td class="n">${f.ci95_low} – ${f.ci95_high}</td><td class="n">${f.r2}</td><td class="n">${f.predicted_s} s / ${f.measured_s} s (${f.relative_error})</td></tr>`).join("")}</table></div>
    <div class="plots" style="margin-top:12px">${r.plots.map((p) => `<img src="/plots/${encodeURIComponent(p)}" alt="${esc(p)}" loading="lazy">`).join("")}</div>`;
}

window.addEventListener("resize", () => { if (state.campaign && state.tab === "campaign" && $("#map")) renderDay(); });
init();
