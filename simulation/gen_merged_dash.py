"""
gen_merged_dash.py -- ONE dashboard carrying both architectures (Nathan, 1 Oct 2026).

    python gen_merged_dash.py            -> dashboard_v13_combined.html
                                            dashboard_v13_combined_STANDALONE.html

Replaces opening two files to compare them.  A toggle switches the whole page
between architecture A (grid-parallel, full/runs, 648 runs) and architecture B
(permanently islanded, full/runs_B, 567 runs), keeping the same configuration and
scenario selected so a flip shows the difference.  Scenarios that do not exist
in the architecture on screen (S2 Grid Islanding in B) are greyed out, never
scored as zero.  An optional overlay draws the other architecture dashed on the
time-series plots, and a strip under the score cards shows both values and the
islanding effect (B - A) for the selection.

HOW IT IS BUILT, AND WHY THIS WAY.  The single-architecture renderer
`generate_dashboard_v13.generate_html` is NOT modified.  Each architecture's
page is rendered by it exactly as before, and this script lifts the data lines
out of those two pages and grafts them -- plus the toggle -- onto the A page.
So the data in the combined page is byte-for-byte what each single page carries
(asserted below), the stripping/decimation logic exists in one place only, and
the single-architecture dashboards are untouched by construction.
"""
import os as _os_
_HERE_ = _os_.path.dirname(_os_.path.abspath(__file__))
import os, sys, json, glob, re, tempfile
sys.path.insert(0, _HERE_)
from v13_full_pipeline import sim, dash

STORES = {"A": "full/runs", "B": "full/runs_B"}
DATA_VARS = ("runs", "combos", "scenarios", "rankings", "summary")


def load(store):
    files = sorted(glob.glob(os.path.join(_HERE_, *store.split("/"), "*.json")))
    runs = [json.load(open(f, encoding="utf-8")) for f in files]
    runs.sort(key=lambda r: (r["combo_id"], r["scenario"]))
    return runs


def jdump(o):
    return json.dumps(o, separators=(",", ":"), default=str)


def render_single(runs, rankings, summary):
    fd, path = tempfile.mkstemp(suffix=".html"); os.close(fd)
    dash.generate_html(runs, rankings, summary, path)
    s = open(path, encoding="utf-8").read(); os.remove(path)
    return s


def data_lines(page):
    """The `const <var> = ...;` lines generate_html writes, one per variable."""
    out = {}
    for ln in page.split("\n"):
        for v in DATA_VARS:
            if ln.startswith(f"const {v} = "):
                assert v not in out, v
                out[v] = ln[len(f"const {v} = "):].rstrip(";")
    assert set(out) == set(DATA_VARS), set(out)
    return out


def common_mean(runs, common):
    """O-7 weighted mean of a combo over the scenarios BOTH architectures have."""
    by = {}
    for r in runs:
        if r["scenario"] in common:
            by.setdefault(r["combo_label"], []).append(r)
    return {c: dash.weighted_avg_score([r["scenario"] for r in rs],
                                       [r["weighted_score"] for r in rs])
            for c, rs in by.items()}


BANNER = {
    "A": ("<b>Architecture A: GRID-PARALLEL</b> &mdash; the campus has a utility tie and can island "
          "(decision A4-a); the tie <b>imports only, never exports</b> (D-5). <b>8 scenarios, total weight 7.50.</b> "
          "In S7b the tie is credited as available a fraction c = {TIE_C} of the time, for region <b>{TIE_REGION}</b> "
          "(decision F-11) &mdash; an expected-energy credit on assumed inputs. The <b>sub-second simulation is islanded in both "
          "architectures</b> (A4-a): every ANDES trace here is an islanded transient. Compare with B on the "
          "<b>common seven scenarios</b> only (the Common 7 column in the rankings)."),
    "B": dash.ARCH_TEXT["B"]["banner"],
}


def build():
    sets = {}
    for a, store in STORES.items():
        runs = load(store)
        archs = {r.get("architecture") for r in runs}   # H-5: no default "A"
        assert archs == {a}, (store, archs)
        sets[a] = dict(runs=runs, rankings=dash.build_rankings(runs),
                       summary=dash.build_summary(runs))
        print(f"  {a}: {len(runs)} runs from {store}/")

    scen = {a: [s for s in dict.fromkeys(r["scenario"] for r in sets[a]["runs"])] for a in sets}
    common = set(scen["A"]) & set(scen["B"])
    assert set(scen["B"]) <= set(scen["A"]), "B has a scenario A lacks"
    pages = {a: render_single(**sets[a]) for a in sets}     # rendered BEFORE the extra columns
    dl = {a: data_lines(pages[a]) for a in pages}
    cm = {a: common_mean(sets[a]["runs"], common) for a in sets}
    for a in sets:
        o = "B" if a == "A" else "A"
        for row in sets[a]["rankings"]:
            c = row["combo_label"]
            row["avg_common"] = round(cm[a][c], 2)
            row["delta_ba"] = round(cm["B"][c] - cm["A"][c], 2)

    # the rankings line is re-dumped with the two new columns; everything else is
    # lifted verbatim from the single-architecture page
    for a in sets:
        assert dl[a]["rankings"] != jdump(sets[a]["rankings"])   # we added columns
        dl[a]["rankings"] = jdump(sets[a]["rankings"])

    # tie credit as the single A page states it
    # A1.9 re-sweep (14 Oct 2026, audit H-5): records written by the run path carry
    # the tie fields under `metrics` only; the top-level copies were stamped by
    # f11_rescore.py MODE=apply.  Read either, as generate_dashboard_v13 does.
    def _tf(r, k):
        v = r.get(k)
        return v if v is not None else (r.get("metrics") or {}).get(k)
    tie = [_tf(r, "s7b_tie_region") for r in sets["A"]["runs"] if r["scenario"].startswith("S7b")]
    tiec = [_tf(r, "s7b_tie_credit") for r in sets["A"]["runs"] if r["scenario"].startswith("S7b")]
    assert len(set(tie)) == 1 and len(set(tiec)) == 1
    banner_a = BANNER["A"].replace("{TIE_REGION}", str(tie[0])).replace("{TIE_C}", f"{tiec[0]:.4f}")

    meta = {a: dict(short=dash.ARCH_TEXT[a]["short"], chip=dash.ARCH_TEXT[a]["chip"],
                    banner=(banner_a if a == "A" else BANNER["B"]),
                    n_runs=len(sets[a]["runs"]), n_scen=len(scen[a]),
                    weight=round(sum(dash.scenario_weight(s) for s in scen[a]), 2))
            for a in sets}

    page = pages["A"]
    lines = page.split("\n")
    out, injected = [], False
    for ln in lines:
        if any(ln.startswith(f"const {v} = ") for v in DATA_VARS):
            if not injected:
                out.append("const DATA = {" + ",".join(
                    a + ":{" + ",".join(f"{v}:{dl[a][v]}" for v in DATA_VARS) + "}" for a in ("A", "B")) + "};")
                out.append(f"const ARCH_META = {jdump(meta)};")
                out.append(f"const ALL_SCENARIOS = {jdump(scen['A'])};")
                out.append("let ARCH = 'A';")
                out.append("let runs = DATA.A.runs, combos = DATA.A.combos, scenarios = ALL_SCENARIOS, "
                           "rankings = DATA.A.rankings, summary = DATA.A.summary;")
                injected = True
            continue
        out.append(ln)
    page = "\n".join(out)

    def sub(old, new, count=1):
        nonlocal page
        n = page.count(old)
        assert n == count, (n, old[:90])
        page = page.replace(old, new)

    # ---- header: architecture-dependent text becomes live spans ----
    at = dash.ARCH_TEXT["A"]
    sub(f"· {at['short']}</title>", "· grid-parallel ⇄ islanded</title>")
    sub(f">{at['short'].upper()}</span></h1>", "><span id=\"archShort\">GRID-PARALLEL</span></span></h1>")
    sub(f"× {len(scen['A'])} scenarios = {len(sets['A']['runs'])} runs<br>",
        "× <span id=\"archNScen\"></span> scenarios = <span id=\"archNRuns\"></span> runs<br>")
    m = re.search(r"(equivalent full cycles \(EFC\)<br>\n    )(.*?)(<br>\n    <b style=\"color:#ffb454\">S7a and S7b)",
                  page, flags=re.S)
    assert m, "banner block not found"
    page = page[:m.start(2)] + "<span id=\"archBanner\"></span>" + page[m.end(2):]
    sub(f"<span class=\"chip\">{at['chip']}</span>", "<span class=\"chip\" id=\"archChip\"></span>")
    sub(f"<b>{at['short']} architecture</b>", "<b id=\"archFoot\">grid-parallel and islanded architectures</b>")

    # ---- the toggle bar, the difference strip, CSS, JS ----
    sub("<!-- ═══ CONTROLS ═══ -->", TOGGLE_HTML + "\n<!-- ═══ CONTROLS ═══ -->")
    sub('<div class="grid metrics-grid" style="margin-bottom:16px;" id="categoryCards"></div>',
        '<div class="grid metrics-grid" style="margin-bottom:10px;" id="categoryCards"></div>\n'
        '<div class="panel arch-diff" id="archDiff" style="margin-bottom:16px;"></div>')
    sub("</style>", TOGGLE_CSS + "\n</style>")
    sub("// Init\nrenderRankings();", TOGGLE_JS + "\n// Init\nrenderRankings();")
    sub("if (scenarios.length) scenarioSelect.value = scenarios[0];\nupdateDashboard();",
        "if (scenarios.length) scenarioSelect.value = scenarios[0];\nbuildIndex(); syncScenarioOptions(); applyArchMeta();\nupdateDashboard();")
    page = page.replace("{DASHBOARD_VERSION}", "v13")

    # ---- integrity: every data line in the combined page is the single page's ----
    for a in ("A", "B"):
        for v in ("runs", "combos", "summary", "scenarios"):
            assert f"{v}:{dl[a][v]}" in page, (a, v)
    return page, meta


TOGGLE_HTML = r"""
<!-- ═══ ARCHITECTURE TOGGLE — merged dashboard, 1 Oct 2026 ═══ -->
<div class="panel arch-bar" style="margin-bottom:16px;">
  <span class="arch-lbl on" id="lblA">Grid-parallel <small>architecture A</small></span>
  <button type="button" id="archSwitch" class="arch-switch" role="switch" aria-checked="false"
          aria-label="Show the islanded architecture"><i></i></button>
  <span class="arch-lbl" id="lblB">Islanded <small>architecture B</small></span>
  <label class="arch-ov" for="overlayChk"><input type="checkbox" id="overlayChk">
    Overlay the other architecture on the plots (dashed)</label>
  <span class="arch-hint">The configuration and scenario stay selected when you flip, so the page shows the difference.
    Scenarios that do not exist in an architecture are greyed out.</span>
</div>"""

TOGGLE_CSS = r"""
  /* ── architecture toggle (merged dashboard) ── */
  .arch-bar { display:flex; flex-wrap:wrap; align-items:center; gap:10px 16px; }
  .arch-lbl { font-weight:600; color:var(--text3); transition:color .15s; }
  .arch-lbl small { display:block; font-weight:500; font-size:11px; letter-spacing:.04em; }
  .arch-lbl.on { color:var(--text); }
  .arch-lbl.on small { color:var(--accent, #62a0ff); }
  .arch-switch { position:relative; width:58px; height:30px; border-radius:15px; padding:0;
    background:#1d2b47; border:1px solid #33476e; cursor:pointer; flex:0 0 auto; }
  .arch-switch i { position:absolute; top:3px; left:3px; width:22px; height:22px; border-radius:50%;
    background:#62a0ff; transition:left .18s ease, background .18s ease; }
  .arch-switch[aria-checked="true"] i { left:31px; background:#3ddc97; }
  .arch-switch:focus-visible { outline:2px solid #62a0ff; outline-offset:3px; }
  .arch-ov { display:flex; align-items:center; gap:7px; font-size:13px; color:var(--text2, #a9b7d0); cursor:pointer; margin-left:auto; }
  .arch-hint { flex-basis:100%; font-size:11.5px; color:var(--text3); }
  .arch-diff { font-size:13px; }
  .arch-diff .ad-head { display:flex; flex-wrap:wrap; gap:6px 18px; align-items:baseline; margin-bottom:8px; }
  .arch-diff .ad-head b { font-size:14px; }
  .arch-diff .ad-grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(118px, 1fr)); gap:8px; }
  .arch-diff .ad-cell { background:var(--surface2); border-radius:8px; padding:8px 10px; }
  .arch-diff .ad-cell span { display:block; font-size:11px; color:var(--text3); text-transform:uppercase; letter-spacing:.05em; }
  .arch-diff .ad-cell em { font-style:normal; font-family:'JetBrains Mono',monospace; font-size:12px; color:var(--text2, #a9b7d0); }
  .arch-diff .ad-cell b { display:block; font-family:'JetBrains Mono',monospace; font-size:15px; margin-top:2px; }
  .arch-diff .up { color:var(--good); } .arch-diff .dn { color:var(--bad); } .arch-diff .eq { color:var(--text3); }
  .arch-diff .ad-note { margin-top:8px; color:var(--warn); font-size:12px; }
  .heatmap-colhdr.na { opacity:.35; }
  .heatmap-cell.na { background:repeating-linear-gradient(135deg,#1a2236 0 6px,#141b2b 6px 12px) !important;
    color:#5b6680 !important; cursor:not-allowed; font-size:10px; }
  .heatmap-cell.na:hover { transform:none; }
  select option:disabled { color:#5b6680; }
"""

TOGGLE_JS = r"""
// ═══ ARCHITECTURE TOGGLE — merged dashboard (1 Oct 2026) ═══
const OTHER = a => (a === 'A' ? 'B' : 'A');
const ARCH_NAME = { A: 'Grid-parallel (A)', B: 'Islanded (B)' };
const INDEX = {};
let overlayOn = false, archNote = '';

function buildIndex() {
  for (const a of ['A', 'B']) {
    INDEX[a] = {};
    for (const k in DATA[a].runs) { const r = DATA[a].runs[k]; INDEX[a][r.combo_label + '__' + r.scenario] = r; }
  }
}
function scenarioApplies(a, sc) { return DATA[a].scenarios.indexOf(sc) !== -1; }
function shortSc(sc) { return String(sc).split(':')[0]; }

function syncScenarioOptions() {
  Array.from(scenarioSelect.options).forEach(o => {
    const ok = scenarioApplies(ARCH, o.value);
    o.disabled = !ok;
    o.textContent = ok ? o.value : o.value + '  — not applicable when islanded';
  });
}

function applyArchMeta() {
  const m = ARCH_META[ARCH];
  const set = (id, v, html) => { const e = document.getElementById(id); if (e) { if (html) e.innerHTML = v; else e.textContent = v; } };
  set('archShort', m.short.toUpperCase());
  set('archNScen', m.n_scen); set('archNRuns', m.n_runs);
  set('archBanner', m.banner, true);
  set('archChip', m.chip);
  const sw = document.getElementById('archSwitch');
  sw.setAttribute('aria-checked', ARCH === 'B' ? 'true' : 'false');
  sw.setAttribute('aria-label', ARCH === 'B' ? 'Show the grid-parallel architecture' : 'Show the islanded architecture');
  document.getElementById('lblA').classList.toggle('on', ARCH === 'A');
  document.getElementById('lblB').classList.toggle('on', ARCH === 'B');
  document.title = 'SMR / BESS AI Data Center Microgrid — v13 · ' + m.short;
}

function setArch(a) {
  if (a === ARCH) return;
  ARCH = a;
  runs = DATA[a].runs; combos = DATA[a].combos; rankings = DATA[a].rankings; summary = DATA[a].summary;
  archNote = '';
  if (!scenarioApplies(a, scenarioSelect.value)) {
    const prev = scenarioSelect.value;
    scenarioSelect.value = DATA[a].scenarios[0];
    archNote = shortSc(prev) + ' does not exist in the islanded architecture (there is no grid to lose) — showing '
             + shortSc(scenarioSelect.value) + ' instead.';
  }
  syncScenarioOptions();
  applyArchMeta();
  renderRankings();
  updateDashboard();
}

document.getElementById('archSwitch').addEventListener('click', () => setArch(OTHER(ARCH)));
document.getElementById('overlayChk').addEventListener('change', e => { overlayOn = e.target.checked; updateDashboard(); });

function renderArchDiff(run) {
  const el = document.getElementById('archDiff');
  if (!el) return;
  const A = ARCH === 'A' ? run : INDEX.A[run.combo_label + '__' + run.scenario];
  const B = ARCH === 'B' ? run : INDEX.B[run.combo_label + '__' + run.scenario];
  let html = '';
  if (!A || !B) {
    html = `<div class="ad-head"><b>${shortSc(run.scenario)} exists only in ${ARCH_NAME[ARCH]}</b>
      <span class="small" style="color:var(--text3)">nothing to compare &mdash; an islanded campus has no grid to lose</span></div>`;
  } else {
    const cats = [['Overall', 'weighted_score'], ['Power', 'cat_power'], ['Frequency', 'cat_freq'],
                  ['Voltage', 'cat_volt'], ['Thermal', 'cat_therm'], ['ESS', 'cat_ess']];
    const cells = cats.map(([lab, k]) => {
      const a = A.metrics[k], b = B.metrics[k];
      if (a == null || b == null) return `<div class="ad-cell"><span>${lab}</span><em>not scored</em><b class="eq">—</b></div>`;
      const d = b - a, cls = Math.abs(d) < 0.05 ? 'eq' : (d > 0 ? 'up' : 'dn');
      return `<div class="ad-cell"><span>${lab}</span><em>A ${fmt(a,1)} · B ${fmt(b,1)}</em>
        <b class="${cls}">${d > 0.049 ? '+' : ''}${fmt(d,1)}</b></div>`;
    }).join('');
    html = `<div class="ad-head"><b>Islanding effect for this selection (B &minus; A)</b>
      <span>A: <b style="color:${verdictColor(A.metrics.verdict)}">${fmt(A.metrics.weighted_score,1)} ${A.metrics.verdict}</b></span>
      <span>B: <b style="color:${verdictColor(B.metrics.verdict)}">${fmt(B.metrics.weighted_score,1)} ${B.metrics.verdict}</b></span>
      <span class="small" style="color:var(--text3)">same configuration, same scenario &mdash; positive means islanded scores higher</span></div>
      <div class="ad-grid">${cells}</div>`;
  }
  if (archNote) html += `<div class="ad-note">${archNote}</div>`;
  el.innerHTML = html;
}

function renderOverlay(run) {
  if (!overlayOn) return;
  const o = OTHER(ARCH);
  const other = INDEX[o][run.combo_label + '__' + run.scenario];
  if (!other) return;
  const tag = ' (' + o + ')';
  const dash = (c, w) => ({ color: c, width: w || 1.3, dash: 'dash' });
  const ox = other.time_min;
  Plotly.addTraces('powerPlot', [
    { x: ox, y: other.smr_mw, mode: 'lines', name: 'SMR output' + tag, line: dash('#ff4488') },
    { x: ox, y: other.total_ess_mw, mode: 'lines', name: 'Slow ESS' + tag, line: dash('#3ddc97') },
    { x: ox, y: other.unmet_mw, mode: 'lines', name: 'Unmet' + tag, line: dash('#ff6b6b', 1.8) },
  ]);
  Plotly.addTraces('freqPlot', [{ x: ox, y: other.freq_hz, mode: 'lines', name: 'Frequency' + tag, line: dash('#c084fc', 1.6) }]);
  const fAll = run.freq_hz.concat(other.freq_hz).filter(v => v > 0);
  Plotly.relayout('freqPlot', { 'yaxis.range': [Math.min(Math.min(...fAll) - 0.5, 56.5), Math.max(Math.max(...fAll) + 0.3, 60.8)] });
  Plotly.addTraces('qualityPlot', [
    { x: ox, y: other.pf_v_min, mode: 'lines', name: 'AC bus min pu' + tag, line: dash('#62a0ff') },
    { x: ox, y: other.pf_line_pct, mode: 'lines', name: 'Peak loading %' + tag, yaxis: 'y2', line: dash('#ff6b6b') },
  ]);
  const tr = other.andes_trace, mine = run.andes_trace;
  if (tr && tr.t && tr.t.length && mine && mine.t && mine.t.length) {
    Plotly.addTraces('transientPlot', [{ x: tr.t, y: tr.f, mode: 'lines', name: 'Frequency' + tag, line: dash('#c084fc', 1.4) }]);
  }
}

// heatmap: same as the single page, with non-applicable scenarios greyed out
function renderHeatmap() {
  const container = document.getElementById('heatmapPlot');
  const metricKey = document.getElementById('heatmapMetric').value;
  const maxVals = { weighted_score: 100, cat_power: 25, cat_freq: 25, cat_volt: 20, cat_therm: 15, cat_ess: 15 };
  const maxV = maxVals[metricKey] || 100;
  const summaryIndex = new Map(summary.map(r => [`${r.combo_label}__${r.scenario}`, r]));
  let html = `<div class="heatmap-html-wrap">
    <div class="heatmap-grid" style="grid-template-columns: 280px repeat(${scenarios.length}, minmax(70px, 1fr));">
    <div class="heatmap-corner">Combo / Scenario <span style="color:var(--text3)">· ${ARCH_NAME[ARCH]}</span></div>`;
  scenarios.forEach(sc => {
    const parts = sc.split(':');
    const na = !scenarioApplies(ARCH, sc);
    html += `<div class="heatmap-colhdr${na ? ' na' : ''}"><div>${parts[0]}</div><div class="sub-label">${na ? 'not applicable' : (parts[1]||'').trim()}</div></div>`;
  });
  combos.forEach(combo => {
    html += `<div class="heatmap-rowhdr">${combo.combo_label}</div>`;
    scenarios.forEach(sc => {
      if (!scenarioApplies(ARCH, sc)) {
        html += `<div class="heatmap-cell na" title="${shortSc(sc)} does not exist in the islanded architecture">n/a</div>`;
        return;
      }
      const row = summaryIndex.get(`${combo.combo_label}__${sc}`);
      const val = row ? row[metricKey] : null;
      const has = val !== null && val !== undefined;
      const score = has ? (val / maxV * 100) : null;
      const label = has ? Math.round(val) : '—';
      const runId = row ? row.run_id : '';
      html += `<button class="heatmap-cell" data-run-id="${runId}" style="background:${scoreColor(score)};color:${scoreTextColor(score)};" title="${combo.combo_label} | ${sc} | ${metricKey}: ${has ? val.toFixed(1) : '—'}">${label}</button>`;
    });
  });
  html += `</div>
    <div class="heatmap-legend"><span>0 points</span><div class="heatmap-legend-bar"></div><span>${maxV} points</span></div>
    <div class="chart-note">Each cell is one run&rsquo;s score in points (of ${maxV}); rows are configurations, columns scenarios. Click a cell to open that run.${maxV === 100 ? ' PASS &ge; 75, DEGRADED 45&ndash;74.9, FAIL &lt; 45.' : ''}</div>
  </div>`;
  container.innerHTML = html;
  container.querySelectorAll('button.heatmap-cell[data-run-id]').forEach(btn => {
    btn.addEventListener('click', () => {
      const rid = btn.getAttribute('data-run-id');
      const r = Object.values(runs).find(r => r.run_id === rid);
      if (r) { setFromRun(r); updateDashboard(); }
    });
  });
}

// rankings: the single page's columns plus the comparable Common-7 mean and B - A
function renderRankings() {
  const sorted = [...rankings].sort((a,b) => {
    const av = a[rankSort.key], bv = b[rankSort.key];
    return rankSort.asc ? (av > bv ? 1 : -1) : (av < bv ? 1 : -1);
  });
  const cols = [
    { key:'rank', label:'#' }, { key:'combo_label', label:'Configuration' },
    { key:'avg_score', label:'Avg' }, { key:'avg_common', label:'Common 7' }, { key:'delta_ba', label:'B − A' },
    { key:'min_score', label:'Min' }, { key:'std_score', label:'Std' },
    { key:'n_pass', label:'Pass' }, { key:'n_degraded', label:'Deg' }, { key:'n_fail', label:'Fail' },
    { key:'avg_power', label:'Pwr' }, { key:'avg_freq', label:'Frq' }, { key:'avg_volt', label:'Vlt' },
    { key:'avg_therm', label:'Thm' }, { key:'avg_ess', label:'ESS' },
  ];
  const th = cols.map(c => `<th data-key="${c.key}">${c.label}${rankSort.key===c.key ? (rankSort.asc?' ↑':' ↓') : ''}</th>`).join('');
  const rows = sorted.map(r => {
    const d = r.delta_ba, dc = d < -0.05 ? 'bad' : d > 0.05 ? 'good' : '';
    return `<tr>
      <td>${r.rank}</td><td>${r.combo_label}</td>
      <td><strong>${r.avg_score}</strong></td><td>${fmt(r.avg_common,2)}</td><td class="${dc}">${d > 0 ? '+' : ''}${fmt(d,2)}</td>
      <td>${r.min_score}</td><td>${r.std_score}</td>
      <td class="good">${r.n_pass}</td><td class="warn">${r.n_degraded}</td><td class="bad">${r.n_fail}</td>
      <td>${r.avg_power}</td><td>${r.avg_freq}</td><td>${r.avg_volt}</td><td>${r.avg_therm}</td><td>${r.avg_ess}</td>
    </tr>`;
  }).join('');
  const m = ARCH_META[ARCH];
  document.getElementById('rankingTable').innerHTML =
    `<div class="small" style="color:var(--text3);margin:0 0 8px;">${ARCH_NAME[ARCH]} &middot; <b>Avg</b> is this architecture's own mean
     (${m.n_scen} scenarios, weight ${m.weight}) and is <b>not</b> comparable across architectures. <b>Common 7</b> is the
     weighted mean over the seven scenarios both architectures have &mdash; compare that. <b>B − A</b> is the islanding effect on it, in points.
     <b>Min</b> worst single scenario &middot; <b>Std</b> standard deviation across scenarios &middot; <b>Pass / Deg / Fail</b> number of scenarios with each verdict &middot;
     <b>Pwr / Frq / Vlt / Thm / ESS</b> average category points (of 25 / 25 / 20 / 15 / 15). All scores in points of 100. Click a column to sort.</div>
     <table class="table"><tr>${th}</tr>${rows}</table>`;
  const rc = document.getElementById('rankCount');
  if (rc) rc.textContent = rankings.length;
  document.querySelectorAll('#rankingTable th').forEach(th => {
    th.addEventListener('click', () => {
      const k = th.dataset.key;
      if (rankSort.key === k) rankSort.asc = !rankSort.asc;
      else { rankSort.key = k; rankSort.asc = k === 'rank' || k === 'combo_label'; }
      renderRankings();
    });
  });
}

// the single page's update, plus the difference strip and the overlay
function updateDashboard() {
  const run = findRun();
  if (!run) return;
  renderCategoryCards(run);
  renderArchDiff(run);
  renderSubMetrics(run);
  renderScoreBreakdown(run);
  renderDetailText(run);
  renderAndesBadge(run);
  document.getElementById('diagramSvg').innerHTML = buildDiagramSvg();
  installDiagramOverlays();
  timeSlider.max = run.time_min.length - 1;
  timeSlider.value = 0;
  updateDiagram(run, 0);
  renderPlots(run);
  renderOverlay(run);
  renderHeatmap();
}
"""


def main():
    page, meta = build()
    out = os.path.join(_HERE_, "dashboard_v13_combined.html")
    open(out, "w", encoding="utf-8").write(page)
    print("  wrote", out, round(os.path.getsize(out) / 1e6, 1), "MB")
    plotly = open(os.path.join(_HERE_, "full", "plotly-2.35.2.min.js"), encoding="utf-8").read()
    tag = '<script src="https://cdn.jsdelivr.net/npm/plotly.js@2.35.2/dist/plotly.min.js"></script>'
    assert page.count(tag) == 1
    sa = page.replace(tag, "<script>" + plotly + "</script>")
    out2 = os.path.join(_HERE_, "dashboard_v13_combined_STANDALONE.html")
    open(out2, "w", encoding="utf-8").write(sa)
    print("  wrote", out2, round(os.path.getsize(out2) / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
