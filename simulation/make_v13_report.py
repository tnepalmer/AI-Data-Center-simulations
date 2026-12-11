#!/usr/bin/env python3
"""Rankings CSV + compact self-contained dashboard for the v12 batch."""
# NOTE (2026-08-30): repointed from batch_v12_results.csv (the pre-relay 54-case
# sweep, archived) to batch_v13_relay_results.csv, which is the same study with
# UFLS/UV relays in the loop. The relay file is a column superset, so every field
# this script reads still resolves.
import os as _os_
_HERE_ = _os_.path.dirname(_os_.path.abspath(__file__))
import csv, base64, os
from collections import defaultdict
from datetime import datetime

# ── O-7 (2026-09-24): this script computed its OWN unweighted mean ──────────
# `avg_score = sum(sc)/len(sc)`, while the dashboard used np.mean.  After O-7
# made the dashboard's mean WEIGHTED, two ranking producers with two different
# means would have disagreed silently -- the exact defect class this project
# keeps finding.  The weight map is imported from smr_bess_sim_v13, which is the
# single authority; it is never redefined here.
#
# The import failing must be LOUD.  Falling back to an unweighted mean would
# reintroduce the divergence while looking like it worked.
try:
    from smr_bess_sim_v13 import weighted_avg_score, SCENARIO_WEIGHTS
except Exception as _e:                                   # pragma: no cover
    raise SystemExit(
        f"make_v13_report: cannot import the O-7 scenario weight map from "
        f"smr_bess_sim_v13 ({type(_e).__name__}: {_e}).  Refusing to fall back "
        f"to an unweighted mean, which would disagree with the dashboard "
        f"silently.")

# ── THIS DATASET PREDATES THE S7 SPLIT ──────────────────────────────────────
# `batch_v13_relay_results.csv` is the 54-case relay study.  Its scenario column
# holds 's2' and 's7' -- the OLD, pre-split S7 at the retired 115-minute island
# (amendment A-W5-a).  It contains no S7a and no S7b.
#
# So the legacy tags are mapped to their PRE-SPLIT baseline weight of 1.0.  They
# are NOT given S7a's 0.75: that weight belongs to one half of a split this
# dataset does not contain, and applying it would be inventing a weighting for
# data that cannot carry it.  Every weight here is therefore 1.0 and the
# weighted mean equals the unweighted one -- but it is routed through the SAME
# function so the two producers can never diverge again.
_LEGACY_TAG_WEIGHT = {"s2": 1.0, "s7": 1.0}

R = list(csv.DictReader(open(_os_.path.join(_HERE_, "batch_v13_relay_results.csv"))))
ok = [r for r in R if r.get("converged") == "1" and r.get("weighted_score")]

def _avg_score(grp, sc):
    """O-7 weighted mean.  Legacy lowercase tags carry the pre-split baseline."""
    names = []
    for g in grp:
        tag = str(g["scenario"]).strip()
        # Route legacy tags through a name the weight map recognises at 1.0.
        names.append("S2" if tag in _LEGACY_TAG_WEIGHT else tag)
    return weighted_avg_score(names, sc)


print("make_v13_report: PRE-SPLIT dataset (batch_v13_relay_results.csv, "
      "54 cases, scenarios s2/s7 only).  Its 's7' is the RETIRED 115-minute "
      "S7 (amendment A-W5-a), not S7a.  All weights are the 1.0 baseline, so "
      "this report's rankings are NOT comparable with the post-split "
      "dashboard's.")

groups = defaultdict(list)
for r in ok:
    groups[(r["smr"], int(r["slow_mw"]), int(r["fast_mw"]))].append(r)

rank_rows = []
for (smr, slow, fast), grp in groups.items():
    sc = [float(g["weighted_score"]) for g in grp]
    nd = [float(g["nadir_hz"]) for g in grp]
    s7 = [g for g in grp if g["scenario"] == "s7"]
    rank_rows.append(dict(
        smr=smr, smr_label=grp[0]["smr_label"], slow_mw=slow, fast_mw=fast,
        combo=f"{slow}/{fast}", n=len(grp),
        avg_score=round(_avg_score(grp, sc),1), min_score=round(min(sc),1),
        worst_nadir_hz=round(min(nd),3),
        s7_nadir_hz=round(min(float(g["nadir_hz"]) for g in s7),3) if s7 else "",
        any_ufls_s1=int(any(int(g["ufls_s1"]) for g in grp)),
        any_ufls_s2=int(any(int(g["ufls_s2"]) for g in grp)),
        reconnect_blocked=int(any(g.get("reconnect_blocked") in ("1",1) for g in grp)),
    ))
rank_rows.sort(key=lambda r: (-r["avg_score"], -float(r["worst_nadir_hz"])))
for i, r in enumerate(rank_rows, 1): r["rank"] = i

keys = ["rank","smr","smr_label","slow_mw","fast_mw","combo","n","avg_score",
        "min_score","worst_nadir_hz","s7_nadir_hz","any_ufls_s1","any_ufls_s2",
        "reconnect_blocked"]
with open(_os_.path.join(_HERE_, "batch_v13_rankings.csv"),"w",newline="") as fp:
    w = csv.DictWriter(fp, fieldnames=keys); w.writeheader()
    for r in rank_rows: w.writerow(r)

def img64(p):
    if not os.path.isfile(p): return ""
    return "data:image/png;base64," + base64.b64encode(open(p,"rb").read()).decode()

n_fail = len(R) - len(ok)
n_ufls1 = sum(int(r["ufls_s1"]) for r in ok)
n_ufls2 = sum(int(r["ufls_s2"]) for r in ok)
worst = min(float(r["nadir_hz"]) for r in ok)

rows_html = "".join(
    f"<tr><td>{r['rank']}</td><td>{r['smr_label']}</td><td><code>{r['combo']}</code></td>"
    f"<td>{r['avg_score']}</td><td>{r['min_score']}</td><td>{r['s7_nadir_hz']}</td>"
    f"<td>{'⚠' if r['any_ufls_s1'] else '—'}</td><td>{'🛑' if r['any_ufls_s2'] else '—'}</td>"
    f"<td>{'blocked' if r['reconnect_blocked'] else 'rode through'}</td></tr>"
    for r in rank_rows)

cells = {}
for r in ok:
    cells[(r["smr"], int(r["slow_mw"]), int(r["fast_mw"]), r["scenario"])] = r
smrs = ["natrium","nuscale","bwrx300"]
labels = {r["smr"]: r["smr_label"] for r in ok}
hm = "<table class='hm'><tr><th>SMR</th><th>BESS</th><th>S7 score</th><th>S7 nadir</th><th>S2 score</th><th>S2 nadir</th></tr>"
def col(s):
    s = float(s); 
    return f"background:rgb({int(200-1.3*s)},{int(80+1.4*s)},80);color:#000"
for smr in smrs:
    for slow in (100,150,200):
        for fast in (50,75,100):
            r7 = cells.get((smr,slow,fast,"s7")); r2 = cells.get((smr,slow,fast,"s2"))
            if not (r7 or r2): continue
            hm += f"<tr><td>{labels.get(smr,smr)}</td><td><code>{slow}/{fast}</code></td>"
            for rr in (r7, r2):
                if rr:
                    mark = " ⚠" if int(rr["ufls_s1"]) else ("" if not int(rr["ufls_s2"]) else " 🛑")
                    hm += (f"<td style='{col(rr['weighted_score'])}'>{rr['weighted_score']}{mark}</td>"
                           f"<td>{rr['nadir_hz']}</td>")
                else:
                    hm += "<td>NC</td><td>—</td>"
            hm += "</tr>"
hm += "</table>"

html = f"""<!DOCTYPE html><html><head><meta charset='utf-8'><title>v13 Dashboard — corrected physics, grid-parallel</title>
<style>body{{background:#0a0a14;color:#dde;font-family:system-ui;max-width:1300px;margin:0 auto;padding:24px}}
h1{{font-size:24px}} h2{{color:#4cf;font-size:18px;margin-top:28px}}
table{{border-collapse:collapse;font-size:13px;width:100%}} td,th{{padding:6px 10px;border-bottom:1px solid #334}}
th{{color:#89a;text-transform:uppercase;font-size:11px;text-align:left}}
.hero{{display:flex;gap:14px;flex-wrap:wrap;margin:16px 0}}
.card{{background:#141425;border:1px solid #334;border-radius:8px;padding:14px 20px;min-width:160px}}
.card .v{{font-size:24px;font-weight:700}} .bad{{color:#f86}} .ok{{color:#8f8}} .warn{{color:#fb4}}
.note{{background:rgba(255,170,68,.08);border-left:3px solid #fb4;padding:10px 14px;margin:10px 0;font-size:14px}}
img{{max-width:100%;border:1px solid #334;border-radius:6px;margin:8px 0}} code{{color:#9cf}}</style></head><body>
<h1>v13 SMR + BESS Microgrid — Corrected-Physics Dashboard <span style='font-size:0.6em;opacity:.85'>GRID-PARALLEL</span></h1>
<p>3 SMRs × 9 BESS combos × (S7 SCRAM, S2 islanding) on the v12 stack:
SCRAM-capped turbine · REGCA1/REECA1/REPCA1 storage with true under-frequency droop ·
correct machine MVA bases · TDS convergence gating. Scoring formula unchanged from v11 for comparability.</p>
<div class='hero'>
<div class='card'><div>Runs</div><div class='v'>{len(R)}</div><div>{n_fail} non-converged (gated out)</div></div>
<div class='card'><div>UFLS S1 trips</div><div class='v warn'>{n_ufls1}</div><div>v11 claimed 9 of 189</div></div>
<div class='card'><div>UFLS S2 trips</div><div class='v {'bad' if n_ufls2 else 'ok'}'>{n_ufls2}</div></div>
<div class='card'><div>Worst nadir</div><div class='v bad'>{worst:.2f} Hz</div><div>v11 claimed 58.80</div></div>
</div>
<div class='note'><b>Headline change vs v11:</b> with the SCRAM physically capped at 30% stored-steam power,
the S7 frequency response is carried by the BESS/TES droop (now real). The island settles ~59.5 Hz
and <b>cannot resynchronize to the grid without secondary frequency control</b> — reclose attempts either
diverge (sync-check would block) or produce a violent transient. v11's clean reconnect was an artifact of
the scrammed reactor re-dispatching itself.</div>
<h2>Validation — v11 vs v12, Natrium S7</h2>
<img src='{img64(_os_.path.join(_HERE_, "V13_validation_natrium_s7.png"))}'/>
<h2>Rankings (avg over S7 + S2)</h2>
<table><tr><th>#</th><th>SMR</th><th>BESS slow/fast</th><th>Avg</th><th>Min</th><th>S7 nadir (Hz)</th><th>UFLS S1</th><th>UFLS S2</th><th>S7 reconnect</th></tr>{rows_html}</table>
<h2>Per-scenario detail</h2>{hm}
<h2>Interpretation</h2>
<ul style='font-size:14px;line-height:1.6'>
<li>BESS sizing now visibly moves the S7 nadir (it changed nothing in v11's batch).</li>
<li>UFLS S1 margins are real and mostly negative at the studied sizings — the honest finding v10's open-loop model was masking.</li>
<li>S2 islanding remains benign for all SMRs (near-balanced island), as before.</li>
<li>Reconnect feasibility is now an explicit result column, not an assumed success.</li>
</ul>
<p style='color:#778;font-size:12px'>Generated {datetime.now().strftime('%Y-%m-%d %H:%M')} · andes_v13.py · ANDES 1.10.1</p>
</body></html>"""
open(_os_.path.join(_HERE_, "dashboard_v13.html"),"w").write(html)
print("rankings + dashboard written;", len(rank_rows), "combos,", len(ok), "scored runs")
