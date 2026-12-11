#!/usr/bin/env python3
"""FP-7 (Final processes) -- fault / critical clearing time and storage N-1 on the
real main transformer.

WHY: run_v13_cct.py and run_v13_n1.py were last run 11 Jun 2026, on the placeholder
main-transformer branch (L_MV x 0.008 pu, no OLTC, no GSU) and on a generic storage
set (150 / 75 / 155 MW) that is no longer any configuration of record.  FP-1 put the
2 x 200 MVA, 15 %Z bank (x 0.1875 pu) and a GSU per reactor into build_9bus.  This
script re-runs both studies on each reactor's configuration of record AND on both
networks (real and placeholder) with everything else held fixed, so the transformer's
own effect is measured, not inferred.

STUDY A -- CCT.  Three-phase fault at bus 4 (34.5 kV), xf = 0.03 pu, cleared after
N cycles; islanded (tie opened at 1 s) and grid-tied.  Sweep stops at the first
unstable clearing time.  Also records how long the GPU bus (8) sits below the GPU
undervoltage pickup (0.70 pu) -- the UV element trips 50 % of the fleet after 0.5 s,
and run_s8_fault has no relays in the loop, so the flag says whether it WOULD operate.

STUDY B -- storage N-1 on S7a.  run_s7_scram (the same call the pipeline makes for
S7a), relays in the loop, with one storage asset out at a time.

Configurations of record (8 halls, 237.29 MW, best catalogue row per reactor in
full/runs, plus BWRX-300's grid-forming design of record, D-1):
  nuscale      flywheel 42.5 MW  + Megapack 48u 187 MW / 749 MWh
  natrium      both 66.5 MW      + Megapack 48u 187 MW / 749 MWh  + TES 155 MW
  bwrx300      flywheel 42.5 MW  + Megapack 48u 187 MW / 749 MWh
  bwrx300_gfm  flywheel 42.5 MW  + grid-forming 275 MW / 550 MWh (REGF1L, 20 ms shed)

Resumable: every finished run is appended to the CSVs below; re-running skips them.
Delete the CSVs to start over.

    python fp7_studies.py            # everything (~1 h on 2 cores; see the ETA it prints)
    python fp7_studies.py cct        # study A only
    python fp7_studies.py n1         # study B only
    python fp7_studies.py smoke      # one run of each, prints timing, writes nothing
"""
import os, sys, time, csv, json, warnings, logging
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
warnings.filterwarnings("ignore"); logging.disable(logging.ERROR)
import numpy as np
import andes_v13 as v12

OUTDIR = os.path.join(HERE, "Track A", "FP7" + os.environ.get("FP7_TAG", ""))
CCT_CSV = os.path.join(OUTDIR, "fp7_cct.csv")
N1_CSV = os.path.join(OUTDIR, "fp7_n1.csv")

CONFIGS = {
    "nuscale":     dict(smr="nuscale", slow=187.0, slow_mwh=749.0, fast=42.5, tes=155.0, gfm=None),
    "natrium":     dict(smr="natrium", slow=187.0, slow_mwh=749.0, fast=66.5, tes=155.0, gfm=None),
    "bwrx300":     dict(smr="bwrx300", slow=187.0, slow_mwh=749.0, fast=42.5, tes=155.0, gfm=None),
    "bwrx300_gfm": dict(smr="bwrx300", slow=275.0, slow_mwh=550.0, fast=42.5, tes=155.0, gfm=275.0),
}
NETWORKS = {"real": True, "placeholder": False}          # UPSTREAM_Z_DERIVED
CYCLES_ISLAND = (3, 6, 9, 12, 15, 18, 24, 30, 36)
CYCLES_TIED = (6, 15, 30)
CYCLES = CYCLES_ISLAND
# LOAD MODEL FOR THE FAULT STUDY ONLY.  The sweep runs constant-power loads (decision
# A2.10-a).  ANDES 1.10's PQ converts to impedance below vmin ONLY in the power flow
# (its TDS equation is p2p*Ppf + p2i*Ipeq*v + p2z*Req*v^2 with no voltage switch), so
# a constant-power load at a bus held at ~0.05 pu has no solution and every fault run
# fails at the fault instant -- measured 21 Oct on both networks, even at 2 cycles.
# Fault studies represent constant-MVA load as constant impedance below ~0.7 pu
# (PSS/E PQBRAK); at 0.05 pu that is the same as constant impedance throughout, which
# is also the basis of the June CCT results.  Constant current was tried and fails on
# the real network.  The N-1 study is unaffected: it keeps the sweep's constant power.
FAULT_LOAD_ZIP = ((0.0, 0.0, 1.0), (0.0, 0.0, 1.0))
SWEEP_LOAD_ZIP = (v12.LOAD_ZIP_P, v12.LOAD_ZIP_Q)
# FP-12 (21 Oct): with the rectifier load model the sweep's own constant-power basis
# solves at a faulted bus (it was the 0.3 MW BOP load behind 64 pu that could not),
# so the fault study runs on it and the constant-impedance stand-in is retired.
if getattr(v12, "RECTIFIER_LOAD", False):
    FAULT_LOAD_ZIP = SWEEP_LOAD_ZIP
OUTDIR_TAG = os.environ.get("FP7_TAG", "")
V_RECOVER_PU, V_RECOVER_S = 0.90, 1.0      # bus 4 back above 0.90 pu within 1 s of clearing
UV_PICKUP_PU, UV_DELAY_S = 0.70, 0.500                     # GPU UV element (topology tab)
GPU_BUS = 7                                                # column of bus 8 in v_buses

CCT_COLS = ["config", "network", "islanded", "cycles", "t_clear_s", "stable", "freq_stable", "nadir_hz",
            "f_max_hz", "v_min_pu", "v4_fault_pu", "gpu_below_uv_s", "uv_would_trip",
            "v4_recover_s", "gfm_i_peak_pu", "elapsed_s"]
N1_COLS = ["config", "network", "case", "slow_mw", "fast_mw", "tes_mw", "gfm_mw", "collapsed",
           "nadir_hz", "margin_s1_mhz", "margin_s2_mhz", "settle45_hz", "f_max_hz", "v_min_pu",
           "relay_ops", "shed_mw", "gfm_i_peak_pu", "elapsed_s"]
TDSFailed = getattr(v12, "TDSFailed", RuntimeError)


def setup(cfg, network, over=None, zip_=None):
    """Set the module globals exactly as v13_full_pipeline.v12_frequency_pass does."""
    c = dict(cfg); c.update(over or {})
    v12.LOAD_ZIP_P, v12.LOAD_ZIP_Q = zip_ or SWEEP_LOAD_ZIP
    v12.UPSTREAM_Z_DERIVED = NETWORKS[network]
    v12.GFM_SLOW_DEFAULT_MW = c["gfm"]
    v12.SLOW_BESS_RATED_MW, v12.SLOW_BESS_RATED_MWH = c["slow"], c["slow_mwh"]
    v12.FAST_BESS_RATED_MW, v12.FAST_BESS_RATED_MWH = c["fast"], c["fast"] * 0.1
    v12.TES_RATED_MW = c["tes"]
    v12.GFM_LAST.clear()
    return c


def gfm_peak():
    g = v12.GFM_LAST
    v = g.get("i_peak_pu", g.get("peak_pu"))
    return round(float(v), 4) if v is not None else ""


def read(path):
    return list(csv.DictReader(open(path))) if os.path.isfile(path) else []


def append(path, cols, row):
    new = not os.path.isfile(path)
    with open(path, "a", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=cols)
        if new:
            w.writeheader()
        w.writerow(row)


def below(t, v, thr, t0):
    """Seconds after t0 that v spends below thr (sum over samples)."""
    m = t >= t0
    tt, vv = t[m], v[m]
    if len(tt) < 2:
        return 0.0
    dt = np.diff(tt)
    return float(np.sum(dt[vv[:-1] < thr]))


def cct_run(name, network, isl, cyc):
    c = setup(CONFIGS[name], network, zip_=FAULT_LOAD_ZIP)
    t0 = time.monotonic()
    t, f, vb, stable = v12.run_s8_fault(c["smr"], cyc / 60.0, islanded=isl)
    rec_s = None
    el = time.monotonic() - t0
    r = dict(config=name, network=network, islanded=isl, cycles=cyc,
             t_clear_s=round(cyc / 60.0, 4), stable=bool(stable), freq_stable=bool(stable),
             elapsed_s=round(el, 1),
             gfm_i_peak_pu=gfm_peak() if c["gfm"] else "")
    if t is not None:
        t = np.asarray(t); f = np.asarray(f); vb = np.asarray(vb)
        tf0, tcl = v12.FAULT_T0, v12.FAULT_T0 + cyc / 60.0
        fault = (t >= tf0) & (t < tcl)
        post = t >= tcl
        rec = np.where(post & (vb[:, 3] >= 0.90))[0]
        gb = below(t, vb[:, GPU_BUS], UV_PICKUP_PU, tf0)
        r.update(nadir_hz=round(float(f.min()), 3), f_max_hz=round(float(f.max()), 3),
                 v_min_pu=round(float(vb[:, :9].min()), 4),
                 v4_fault_pu=round(float(vb[fault, 3].min()), 4) if fault.any() else "",
                 gpu_below_uv_s=round(gb, 3), uv_would_trip=bool(gb > UV_DELAY_S),
                 v4_recover_s=round(float(t[rec[0]] - tcl), 3) if len(rec) else "")
        rec_s = float(t[rec[0]] - tcl) if len(rec) else None
        # run_s8_fault judges stability on frequency only; a bus that never comes back
        # is a voltage collapse, not a stable case.
        if stable and (rec_s is None or rec_s > V_RECOVER_S):
            r["stable"] = False
    return r


def n1_run(name, network, case, over):
    c = setup(CONFIGS[name], network, over)
    t0 = time.monotonic()
    r = dict(config=name, network=network, case=case, slow_mw=c["slow"] if not c["gfm"] else 0.0,
             fast_mw=c["fast"], tes_mw=c["tes"] if c["smr"] == "natrium" else 0.0,
             gfm_mw=c["gfm"] or 0.0)
    try:
        (t, f, vb), info = v12.run_s7_scram(c["smr"], try_reconnect=False)
        t = np.asarray(t); f = np.asarray(f); vb = np.asarray(vb)
        ev = info.get("relay_events") or []
        i45 = min(int(np.searchsorted(t, 45.0)), len(f) - 1)
        nad = float(f[t >= 10.0].min())
        r.update(collapsed=False, nadir_hz=round(nad, 3),
                 margin_s1_mhz=round((nad - 59.3) * 1000, 1), margin_s2_mhz=round((nad - 58.5) * 1000, 1),
                 settle45_hz=round(float(f[i45]), 3), f_max_hz=round(float(f.max()), 3),
                 v_min_pu=round(float(vb[:, :9].min()), 4),
                 relay_ops="+".join(e.get("name", "?") for e in ev) or "none",
                 shed_mw=round(sum(float(e.get("shed_mw", 0.0)) for e in ev), 1),
                 gfm_i_peak_pu=gfm_peak() if c["gfm"] else "")
    except TDSFailed:
        r.update(collapsed=True, relay_ops="ISLAND COLLAPSE")
    r["elapsed_s"] = round(time.monotonic() - t0, 1)
    return r


def n1_cases(name):
    cfg = CONFIGS[name]
    out = [("all assets", {})]
    if cfg["gfm"]:
        out.append(("grid-forming inverter out", dict(gfm=None, slow=0.0, slow_mwh=0.0)))
    else:
        out.append(("slow BESS out", dict(slow=0.0, slow_mwh=0.0)))
    out.append(("fast layer out", dict(fast=0.0)))
    if cfg["smr"] == "natrium":
        out.append(("TES out", dict(tes=0.0)))
    return out


def eta(done, total, t_start):
    if not done:
        return ""
    s = (time.monotonic() - t_start) / done * (total - done)
    return f"  ETA {int(s // 60)} min"


def study_cct():
    rows = read(CCT_CSV)
    key = lambda r: (r["config"], r["network"], str(r["islanded"]), int(r["cycles"]))
    done = {key(r) for r in rows}
    unstable = {(r["config"], r["network"], str(r["islanded"])) for r in rows if r["stable"] == "False"}
    plan = [(n, net, isl) for n in CONFIGS for net in NETWORKS for isl in (True, False)]
    total = sum(len(CYCLES_ISLAND if isl else CYCLES_TIED) for _, _, isl in plan); k = 0
    ts = time.monotonic(); ran = 0
    print(f"[CCT] {len(plan)} sweeps, {total} runs at most; {len(done)} already done", flush=True)
    for n, net, isl in plan:
        for cyc in (CYCLES_ISLAND if isl else CYCLES_TIED):
            k += 1
            if (n, net, str(isl)) in unstable:
                break
            if (n, net, str(isl), cyc) in done:
                continue
            r = cct_run(n, net, isl, cyc); ran += 1
            append(CCT_CSV, CCT_COLS, r)
            print(f"[CCT {k:3d}/{total}] {n:12s} {net:11s} {'island' if isl else 'tied  '} {cyc:2d} cyc: "
                  f"{'STABLE  ' if r['stable'] else 'UNSTABLE'} nadir {r.get('nadir_hz','-')}  "
                  f"GPU<0.70pu {r.get('gpu_below_uv_s','-')} s  ({r['elapsed_s']} s){eta(ran, total - len(done), ts)}",
                  flush=True)
            if not r["stable"]:
                unstable.add((n, net, str(isl)))
                break
    print("[CCT] COMPLETE", flush=True)


def study_n1():
    rows = read(N1_CSV)
    done = {(r["config"], r["network"], r["case"]) for r in rows}
    plan = [(n, net, case, over) for n in CONFIGS for net in NETWORKS for case, over in n1_cases(n)]
    ts = time.monotonic(); ran = 0
    todo = [p for p in plan if (p[0], p[1], p[2]) not in done]
    print(f"[N-1] {len(plan)} runs; {len(plan) - len(todo)} already done", flush=True)
    for i, (n, net, case, over) in enumerate(todo, 1):
        r = n1_run(n, net, case, over); ran += 1
        append(N1_CSV, N1_COLS, r)
        print(f"[N-1 {i:2d}/{len(todo)}] {n:12s} {net:11s} {case:26s}: "
              f"{'COLLAPSE' if r['collapsed'] else 'nadir ' + str(r['nadir_hz']) + ' Hz, ' + r['relay_ops']}"
              f"  ({r['elapsed_s']} s){eta(ran, len(todo), ts)}", flush=True)
    print("[N-1] COMPLETE", flush=True)


def summarise():
    """Write fp7_summary.json and print the comparison the map rows need."""
    out = {"cct": {}, "n1": {}}
    for r in read(CCT_CSV):
        k = f"{r['config']}|{r['network']}|{'island' if r['islanded'] == 'True' else 'tied'}"
        d = out["cct"].setdefault(k, dict(last_stable=None, first_unstable=None, uv_trip_from=None))
        c = int(r["cycles"])
        if r["stable"] == "True":
            d["last_stable"] = max(d["last_stable"] or 0, c)
            if r["uv_would_trip"] == "True" and (d["uv_trip_from"] is None or c < d["uv_trip_from"]):
                d["uv_trip_from"] = c
        else:
            d["first_unstable"] = c
    for r in read(N1_CSV):
        out["n1"][f"{r['config']}|{r['network']}|{r['case']}"] = {
            k: r[k] for k in ("collapsed", "nadir_hz", "margin_s1_mhz", "margin_s2_mhz", "relay_ops", "shed_mw", "gfm_i_peak_pu")}
    json.dump(out, open(os.path.join(OUTDIR, "fp7_summary.json"), "w"), indent=1)
    print("\nCCT (cycles: last stable / first unstable; GPU UV would trip from):")
    for k, d in out["cct"].items():
        print(f"  {k:36s} {d['last_stable']} / {d['first_unstable'] or 'none tried'}   UV from {d['uv_trip_from']}")
    print("\nN-1 on S7a (nadir Hz, margin to 59.3 / 58.5 in mHz, relays):")
    for k, d in out["n1"].items():
        print(f"  {k:52s} " + ("COLLAPSE" if d["collapsed"] == "True" else
              f"{d['nadir_hz']}  {d['margin_s1_mhz']} / {d['margin_s2_mhz']}  {d['relay_ops']}"))
    print(f"\nWritten: {os.path.join(OUTDIR, 'fp7_summary.json')}")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    os.makedirs(OUTDIR, exist_ok=True)
    print(f"FP-7 | ANDES {__import__('andes').__version__} | campus {sum(v12.v10.LOAD_S7.values()):.2f} MW | "
          f"main transformer real x = {v12.upstream_z(300.0)['L_MV'][1] if hasattr(v12, 'upstream_z') else 'see andes_v13'}",
          flush=True)
    if what == "smoke":
        t = time.monotonic(); r = cct_run("nuscale", "real", True, 6); print("CCT smoke", r)
        r = n1_run("nuscale", "real", "all assets", {}); print("N-1 smoke", r)
        print(f"smoke total {time.monotonic() - t:.0f} s"); sys.exit(0)
    if what in ("all", "cct"):
        study_cct()
    if what in ("all", "n1"):
        study_n1()
    summarise()
