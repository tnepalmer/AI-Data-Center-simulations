#!/usr/bin/env python3
"""validation_dashboard_v13.html — the credibility story: how the model
was broken, how it was fixed, how we know it's right, and where the
design cliffs are.  Self-contained; embeds all study CSVs + figures."""
import os as _os_
_HERE_ = _os_.path.dirname(_os_.path.abspath(__file__))
import base64, csv, os, re
from datetime import datetime

HERE = _HERE_
def img64(p):
    p = os.path.join(HERE, p)
    if not os.path.isfile(p): return ""
    return "data:image/png;base64," + base64.b64encode(open(p,"rb").read()).decode()

def rd(p):
    p = os.path.join(HERE, p)
    return list(csv.DictReader(open(p))) if os.path.isfile(p) else []

def table(rows, cols, hl=None):
    if not rows: return "<p class='muted'>(no data)</p>"
    h = "<table><tr>" + "".join(f"<th>{c}</th>" for c in cols) + "</tr>"
    for r in rows:
        cls = hl(r) if hl else ""
        h += f"<tr class='{cls}'>" + "".join(f"<td>{r.get(c,'')}</td>" for c in cols) + "</tr>"
    return h + "</table>"

reg = [l.strip() for l in open(os.path.join(HERE,"regression_results.txt")) if l.startswith("[")]
reg_rows = []
for l in reg:
    m = re.match(r"\[(PASS|FAIL)\] (\w+): (.*)", l)
    if m: reg_rows.append(dict(status=m.group(1), check=m.group(2), detail=m.group(3)))

wscc = open(os.path.join(HERE,"validation_wscc9.txt")).read()
sfr = rd("validation_sfr.csv")
cct = rd("cct_results.csv")
n1a = rd("n1_results.csv")
n1b = rd("n1_relay_results.csv")
s7t = rd("s7t_turbine_trip.csv")

cct_sum = []
for smr in ("natrium","nuscale","bwrx300"):
    for isl in ("True","False"):
        grp = [r for r in cct if r["smr"]==smr and r["islanded"]==isl]
        if not grp: continue
        st = [int(r["cycles"]) for r in grp if r["stable"]=="True"]
        un = [int(r["cycles"]) for r in grp if r["stable"]=="False"]
        cct_sum.append(dict(SMR=smr, mode="islanded" if isl=="True" else "grid-tied",
            last_stable=f"{max(st)} cyc ({max(st)/60*1000:.0f} ms)" if st else "—",
            first_unstable=f"{min(un)} cyc" if un else f"> {max(st)} cyc (sweep ceiling)",
            margin="≥ 3× typical 3–6 cycle clearing"))

html = f"""<!DOCTYPE html><html><head><meta charset='utf-8'>
<title>v13 Validation &amp; Design-Studies Dashboard — grid-parallel</title><style>
body{{background:#0a0a14;color:#dde;font-family:system-ui;max-width:1250px;margin:0 auto;padding:24px;line-height:1.55}}
h1{{font-size:25px;margin-bottom:4px}} h2{{color:#4cf;font-size:19px;margin-top:34px;border-bottom:1px solid #2a2a44;padding-bottom:6px}}
h3{{color:#bbe;font-size:15px}} p,li{{font-size:14px}} .muted{{color:#88a}}
table{{border-collapse:collapse;font-size:13px;width:100%;margin:10px 0}}
td,th{{padding:6px 10px;border-bottom:1px solid #2a2a44;text-align:left}}
th{{color:#89a;text-transform:uppercase;font-size:11px}}
tr.bad td{{background:rgba(255,80,80,.10)}} tr.good td{{background:rgba(80,220,120,.07)}}
.pass{{color:#7f7;font-weight:700}} .fail{{color:#f77;font-weight:700}}
.note{{background:rgba(255,170,68,.08);border-left:3px solid #fb4;padding:10px 14px;margin:12px 0;font-size:14px}}
.key{{background:rgba(0,200,255,.07);border-left:3px solid #4cf;padding:10px 14px;margin:12px 0;font-size:14px}}
img{{max-width:100%;border:1px solid #2a2a44;border-radius:6px;margin:8px 0}}
code{{color:#9cf}} pre{{background:#11111e;padding:10px;border-radius:6px;font-size:12px;overflow-x:auto}}</style></head><body>

<h1>v13 Validation &amp; Design-Studies Dashboard <span style='font-size:0.6em;letter-spacing:.06em;opacity:.85'>GRID-PARALLEL</span></h1>
<p class='muted'><b>Architecture: grid-parallel</b> — behind-the-meter with islanding capability (decision 2026-09-03). Every study on this page is grid-parallel; the off-grid comparison is Track F.</p>
<p class='muted'>Companion to <code>dashboard_v13_full.html</code> (the configuration explorer).
This page answers two different questions: <b>why the model should be believed</b>, and
<b>where the design's cliff edges are</b>. Generated {datetime.now().strftime('%Y-%m-%d %H:%M')}.</p>

<h2>1 — Why this page exists: the v11 lesson</h2>
<p>Through v11, every sprint validated by comparing the new model to the previous model. That
workflow cannot detect a shared defect, and twice it didn't: the storage droop controller never
injected a megawatt (a 380 MW fleet changed the SCRAM nadir by 0.0015 Hz), and the "scrammed"
reactor re-dispatched itself to ~76% of pre-event load through its still-live governor. Both
survived five sprints of "validated, complete." Everything on this page is the antidote:
external anchors, closed-form cross-checks, null tests, and bounding cases.</p>
<img src='{img64("V13_validation_natrium_s7.png")}'/>
<p class='muted'>v11 (broken) vs v12 (corrected), Natrium S7: the self-rescuing governor exposed
(top right), the inert ESD1 vs real REGC droop (bottom left), sizing sensitivity restored (bottom right).</p>

<h2>2 — Falsification regression suite <span class='{'pass' if all(r['status']=='PASS' for r in reg_rows) else 'fail'}'>{sum(r['status']=='PASS' for r in reg_rows)} / {len(reg_rows)} PASS</span></h2>
<p>Each check encodes a failure mode that actually occurred. The suite gates every future model
change (<code>python run_v13_regression.py</code>, exit code = failures).</p>
{table(reg_rows, ["status","check","detail"], hl=lambda r: "good" if r["status"]=="PASS" else "bad")}

<h2>3 — Anchor 1: Anderson &amp; Fouad WSCC 9-bus benchmark</h2>
<p>The most-published transient-stability case in existence, run with the <b>same TDS settings,
fault application, and stability logic</b> as the v12 fault study — validating the methodology,
not just the tool. Textbook event: 3φ fault at bus 7, cleared at 5 cycles by tripping line 5-7.</p>
<pre>{wscc}</pre>
<div class='key'>Gen-2 first swing <b>83.4° vs ~85° published</b> (≈2%); stable exactly as the
textbook says; CCT bracket 0.133–0.167 s consistent with literature (~0.16 s).</div>

<h2>4 — Anchor 2: closed-form frequency-response cross-check</h2>
<p>A pure +50 MW load step on each islanded microgrid vs textbook closed forms. ROCOF tests the
corrected inertia/MVA bases (v11's base error would read ~45% low); the droop-equilibrium settle
tests that the storage plants deliver their nameplate MW/Hz (v11's inert ESD1 would be ~2.5× off).
The residual settle error is explained by the documented ±0.036 Hz IEEE 1547 deadband.</p>
<div class='key'><b>Re-anchored 7 Oct 2026 (A6.0-c).</b> The D1 secondary loop is switched off for this
check (<code>SEC_ENABLED = False</code>): the closed form is a primary-response equilibrium, and with the
loop on the island returns to 60 Hz, so the bare comparison read ~100 % settle error. ROCOF error
<b>1.7–2.4 %</b>; settle error after the deadband correction (<code>settle_db_err_pct</code>) <b>−1.9 to −2.4 %</b>.
The independent MATLAB/Octave SFR anchor (<code>matlab_anchor/</code>) was regenerated the same day:
<b>3/3 PASS</b>, ROCOF error −0.16 / −0.88 / −0.93 %, nadirs identical to 11 Sep.</div>
{table(sfr, list(sfr[0].keys()) if sfr else [])}

<h2>5 — S8: three-phase fault &amp; critical clearing time</h2>
<p>S2/S7 are power-balance events; S8 is the short-circuit class the Sprint-1 AVR and inverter
ride-through logic exist for. Severe 3φ fault (faulted bus collapses to 0.07 pu) at the
DataCentre MV bus, h = 1/240 s.</p>
{table(cct_sum, ["SMR","mode","last_stable","first_unstable","margin"])}
<img src='{img64("V13_s8_fault_cct.png")}'/>
<div class='key'>All islanded CCTs ≥ 300 ms vs 50–100 ms real protection clearing — healthy 3–6×
transient-stability margins. First scenario class where Natrium's storage visibly differentiates
(rides beyond the sweep ceiling). Note: the GPU bus dips below the ITIC ride-through floor during
the fault — half the fleet is assumed to trip (protection layer, §7).</div>

<h2>6 — Bridge N-1: one storage asset offline during SCRAM</h2>
<h3>6a — Without protection (bounding case: relays fail to operate)</h3>
{table(n1a, ["smr","case","nadir_hz","settle45_hz","ufls_s1","ufls_s2"],
       hl=lambda r: "bad" if r.get("ufls_s2")=="1" else "")}
<h3>6b — With protection in-loop (UFLS operates)</h3>
{table(n1b, ["smr","case","nadir_hz","settle45_hz","shed_mw","relay_ops"],
       hl=lambda r: "good")}
<div class='note'><b>The design statement:</b> unprotected, every single-BESS contingency
escalates through UFLS S2 and NuScale fast-out approaches the 57.0 Hz generator-trip floor.
With PRC-006-style UFLS in-loop, a <b>single 25 MW stage-1 shed</b> arrests every event — but
margins to stage 2 are razor-thin (NuScale fast-out bottoms 15 mHz above the 58.5 Hz pickup).
Protection is a load-bearing layer, not a backstop, and the BESS fleet has no redundancy at the
recommended sizing.</div>

<h2>7 — Protection-in-loop: how relays were coupled</h2>
<p>ANDES 1.10 has no condition-triggered relay model, so relays operate by fixed-point event
coupling: run the TDS, detect the earliest new pickup (UFLS 59.3 / 58.5 Hz with 6-cycle delay,
10% / 15% blocks, NERC PRC-006-style; GPU undervoltage per the ITIC curve), schedule its shed as
a timed event, re-run — one event admitted per iteration so a stage-1 shed can prevent stage 2
(causality). Sheds latch: PRC-006 restoration is operator-paced minutes-scale block re-pickup,
outside the 70 s horizon; GPU compute restarts from checkpoint over ~10+ min (economics layer, v13).</p>

<h2>8 — Turbine-trip bounding case: the assumption Natrium's ranking rests on</h2>
<p>S7 assumes the turbine-generator survives the reactor trip — that is where the 30%
stored-steam bridge comes from, and Natrium's TES discharges through the <b>same turbine</b>.
S7T trips both together:</p>
{table(s7t, ["smr","islanded","survived","outcome"],
       hl=lambda r: "bad" if r.get("survived")=="False" else "good")}
<div class='note'>Islanded: <b>collapse for all three SMRs</b> — no synchronous source remains
and grid-following storage cannot form a grid, regardless of installed MW/MWh. S7 outcomes are
therefore bracketed by one assumption: turbine survives → managed 25 MW shed; turbine doesn't →
total facility blackout. This is the quantitative motivation for the v13 grid-forming BESS (REGF1).</div>

<h2>9 — Reconnection finding (documented, not simulated)</h2>
<p>Post-SCRAM the island settles 0.4–0.5 Hz low — droop control holds a deficit-proportional
offset by design, indefinitely — so the island sits permanently outside any IEEE 1547-class
sync-check window. The scenario's t = 150 min reconnect is <b>not achievable as modeled</b>; the
<code>reconnect_blocked</code> flags in the batch CSVs are the evidence. Resynchronization needs
secondary frequency control, a grid-forming asset, or a deliberate deep-shed-to-balance sequence —
controlled sequence-of-events studies, deliberately out of v12's autonomous-response scope.</p>

<h2>v13 roadmap</h2>
<ol style='font-size:14px'>
<li><b>Grid-forming slow BESS (REGF1)</b> — survive full SCRAM / turbine trip, real black start,
island frequency restoration.</li>
<li><b>Resynchronization sequences</b> — sync-check supervision + IEEE 2030.7-style controlled resync.</li>
<li><b>Economics layer</b> — prices the 25 MW shed, the N-1 redundancy question, and TES value.</li>
</ol>
<p class='muted'>Sources: Anderson &amp; Fouad, <i>Power System Control and Stability</i> (benchmark);
NERC PRC-006 (UFLS philosophy); IEEE 1547-2018 (droop deadband, sync windows); ITIC/CBEMA curve
(IT ride-through); WECC REGC/REEC/REPC model specs; ANDES 1.10.1. All inputs reproducible from
the scripts and CSVs in this folder.</p>
</body></html>"""
open(os.path.join(HERE, "validation_dashboard_v13.html"), "w").write(html)
print("written", len(html)//1024, "KB")
