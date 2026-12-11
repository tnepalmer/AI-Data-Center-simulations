#!/usr/bin/env python3
"""
F2-a — the grid-forming former OUTSIDE the one cell Track C measured it in.

Track C measured the former in exactly one cell: BWRX-300 x S7 x full campus
load.  Three questions it could not answer, and this script answers them one
controlled axis at a time, holding EVERYTHING else at the published values:

  A0  BWRX-300 x S7  x 250.0 MW   -- the ANCHOR.  Track C's own cell, re-run
                                     through the new build_9bus flag so the
                                     three new cases have an in-harness
                                     reference rather than a cross-harness one.
  A1  BWRX-300 x S2  x 127.1 MW   -- what does the former do under GRID
                                     ISLANDING, where the machine never trips?
  A2  NuScale  x S7  x 250.0 MW   -- with the synchronous machine still
                                     running (post_scram_frac 0.75), does the
                                     former HELP the governor or FIGHT it?
  A3  BWRX-300 x S7  x 127.1 MW   -- PARTIAL CAMPUS LOAD.

Each case runs TWO ARMS: `gfm` (275 MW grid-forming inverter in place of the
slow BESS) and `gfl` (the published grid-following slow BESS).  Both arms get
the island meters, so the frequency comparison is on the same signal.

WHY 275 MW:  C2.4-a's ladder.  212 MW is the derived hard floor on current,
250 MW puts the 58.7 MW checkpoint ON the UFLS pickup line (uncallable),
275 MW is the smallest rating at which "the checkpoint holds" is a
MEASUREMENT, and 300 MW is a margin policy that is Nathan's to set.  275 is
therefore the only rating in the ladder chosen by measurement, and holding it
fixed across all four cases is what makes these a controlled extension of
Track C rather than a new sweep.  It is an INVERTER rating, never a reactor
rating.

WHY 127.1 MW FOR PARTIAL LOAD:  it is `LOAD_S2`, an existing frozen Track A
load vector (50.8 % of the 250.0 MW campus).  Inventing a new load vector
would be a new load input, and the W5 load-input freeze was declared on
2026-09-24.  Combining two frozen inputs is not.

SOLVER STEP: every run here is at ANDES_TSTEP_GRIDFORMED = 1/240 s, passed
EXPLICITLY, including the grid-FOLLOWING arms.  Grid-formed cases are
step-sensitive (C2.3-a); the grid-following arms are not (Q13: nadirs move
< 2 mHz), so running both at 1/240 costs the gfl arm nothing and removes the
step as a confound.  ANDES_TSTEP_SWEEP = 1/30 -- the step the 567 published
runs were computed at -- is NOT used here and is not touched.

RELAYS: single TDS, relays SCANNED post-hoc with the project's own
`_scan_relay_events` and NOT actuated (`--relays` runs the fixed-point loop
instead).  Where a stage would pick up, the trace after that instant is an
UN-SHED island and is therefore pessimistic; that is stated per case rather
than hidden.
"""
import os, sys, time, json, argparse, warnings, logging
warnings.filterwarnings("ignore")
logging.disable(logging.ERROR)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import andes_v13 as v12
import andes_base_v13 as v10

BASE = v12.BASE_MVA
FN = v12.FN
GFM_RATING_MW = 275.0                      # INVERTER MW (C2.4-a ladder)
H = v12.ANDES_TSTEP_GRIDFORMED             # 1/240 s, explicit, grid-formed

CASES = {
    # key: (smr, scenario, load dict name, tf, t_event)
    "A0_anchor_bwrx_s7_full":   ("bwrx300", "S7", "LOAD_S7", 40.0, 10.0),
    "A1_s2_bwrx_island":        ("bwrx300", "S2", "LOAD_S2", 100.0, 15.0),
    "A2_s7_nuscale_full":       ("nuscale", "S7", "LOAD_S7", 40.0, 10.0),
    "A3_s7_bwrx_partial":       ("bwrx300", "S7", "LOAD_S2", 40.0, 10.0),
}
LOADS = {"LOAD_S7": v10.LOAD_S7, "LOAD_S2": v10.LOAD_S2}


def build_case(smr, scenario, ld, gfm, extra=None):
    """Mirror of the published scenario runner with ONE thing changed."""
    gkw = dict(gfm_slow_mw=GFM_RATING_MW) if gfm else {}
    if scenario == "S2":
        ss = v12.build_9bus(smr, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"],
                            ld["bop_mw"], design="improved",
                            extra_shunts=["Sh_Osc"] + list(extra or []),
                            avr_enabled=True, bess_dynamic=True,
                            tes_dynamic=False, island_meters=True, **gkw)
        v10._apply_island(ss, t_island=5.0)
        v10._apply_gpu_oscillation(ss, ld["gpu_mw"] / BASE, t_start=15.0)
        return ss
    # S7 — islanded partial SCRAM, NO reconnect (Track F: there is no tie)
    gen_pu = sum(ld.values()) / BASE
    ss = v12.build_9bus(smr, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"],
                        ld["bop_mw"], design="improved",
                        extra_shunts=["Sh_GPU"] + list(extra or []),
                        avr_enabled=True, bess_dynamic=True,
                        tes_dynamic=True, island_meters=True, **gkw)
    v10._apply_island(ss, t_island=5.0)
    v12._apply_scram_v12(ss, smr, gen_pu, "improved", t0=10.0,
                         decay_fraction=v12.DECAY_HEAT_FRACTION,
                         total_load_mw=sum(ld.values()), gpu_mw=ld["gpu_mw"],
                         islanded=True, bess_dynamic=True, tes_dynamic=True)
    return ss


def dwell_below(t, f, thr):
    """Longest CONTINUOUS time below `thr` — the project's own UFLS
    criterion is continuity for 100 ms, not a nadir touch (C3 relay)."""
    below = f < thr
    best = 0.0
    i = 0
    while i < len(t):
        if below[i]:
            j = i
            while j < len(t) and below[j]:
                j += 1
            best = max(best, float(t[min(j, len(t) - 1)] - t[i]))
            i = j
        else:
            i += 1
    return best


def metrics(ss, t, f_rotor, vb, t_ev, ld, tag):
    t = np.asarray(t)
    m = t >= t_ev
    f_isl, src = v12.island_freq(ss, bus=8)
    f_isl = np.asarray(f_isl)
    f5, _ = v12.island_freq(ss, bus=5)
    out = dict(freq_signal=src, n_steps=int(len(t)),
               step_effective_s=float(np.median(np.diff(t))),
               t_end=float(t[-1]))
    out["f_isl_nadir"] = float(np.min(f_isl[m]))
    out["f_isl_peak"] = float(np.max(f_isl[m]))
    out["f_isl_settle"] = float(f_isl[-1])
    out["f_isl5_nadir"] = float(np.min(np.asarray(f5)[m]))
    out["f_rotor_nadir"] = float(np.min(np.asarray(f_rotor)[m]))
    out["f_rotor_settle"] = float(np.asarray(f_rotor)[-1])
    out["rotor_minus_island_max_mHz"] = float(
        np.max(np.abs(np.asarray(f_rotor)[m] - f_isl[m])) * 1000.0)
    out["v_min"] = float(np.min(np.asarray(vb)[m][:, :9]))
    out["v_max"] = float(np.max(np.asarray(vb)[m][:, :9]))
    out["ufls_s1_dwell_s"] = round(dwell_below(t[m], f_isl[m], 59.3), 4)
    out["ufls_s2_dwell_s"] = round(dwell_below(t[m], f_isl[m], 58.5), 4)
    out["ufls_s1_would_pick_up"] = out["ufls_s1_dwell_s"] >= 0.100
    out["ufls_s2_would_pick_up"] = out["ufls_s2_dwell_s"] >= 0.100
    # machine
    pe_m = np.asarray(v12._get_state_data(ss, ss.GENROU.Pe)).flatten() * BASE
    out["machine_pe_pre_mw"] = float(np.mean(pe_m[(t > t_ev - 2) & (t < t_ev)]))
    out["machine_pe_min_mw"] = float(np.min(pe_m[m]))
    out["machine_pe_max_mw"] = float(np.max(pe_m[m]))
    out["machine_pe_end_mw"] = float(pe_m[-1])
    # the former
    if hasattr(ss, "REGF1") and ss.REGF1.n:
        pe_f = np.asarray(v12._get_state_data(ss, ss.REGF1.Pe))[:, 0] * BASE
        sn = float(ss.REGF1.Sn.v[0])
        out["former_sn_mw"] = sn
        out["former_pe_peak_mw"] = float(np.max(np.abs(pe_f[m])))
        out["former_pe_peak_pu"] = float(np.max(np.abs(pe_f[m])) / sn)
        out["former_pe_end_mw"] = float(pe_f[-1])
        over = np.abs(pe_f[m]) > 1.20 * sn
        out["former_t_over_1p2pu_s"] = float(np.sum(over) *
                                             out["step_effective_s"])
        out["current_verdict_held"] = bool(out["former_t_over_1p2pu_s"] == 0.0)
    # grid-following storage fleet
    if hasattr(ss, "REGCA1") and ss.REGCA1.n:
        pe_c = np.asarray(v12._get_state_data(ss, ss.REGCA1.Pe)) * BASE
        for i, idx in enumerate(ss.REGCA1.idx.v):
            out[f"gfl_{idx}_peak_mw"] = float(np.max(np.abs(pe_c[m][:, i])))
            out[f"gfl_{idx}_end_mw"] = float(pe_c[m][-1, i])
    # relays, scanned not actuated
    ev = v12._scan_relay_events(t, f_isl, np.asarray(vb), sum(ld.values()),
                                ld["gpu_mw"], [])
    out["relay_events_scanned_on_island_freq"] = ev
    ev_r = v12._scan_relay_events(t, np.asarray(f_rotor), np.asarray(vb),
                                  sum(ld.values()), ld["gpu_mw"], [])
    out["relay_events_scanned_on_rotor"] = ev_r
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True, choices=sorted(CASES))
    ap.add_argument("--arm", required=True, choices=["gfm", "gfl"])
    ap.add_argument("--tf", type=float, default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    smr, scenario, ldname, tf, t_ev = CASES[a.case]
    tf = a.tf or tf
    ld = LOADS[ldname]
    gfm = a.arm == "gfm"
    t0 = time.time()
    rec = dict(case=a.case, arm=a.arm, smr=smr, scenario=scenario,
               load=ldname, load_total_mw=round(sum(ld.values()), 2),
               load_tiers=ld, tf=tf, t_event=t_ev,
               step_requested_s=H, step_constant="ANDES_TSTEP_GRIDFORMED",
               gfm_inverter_mw=GFM_RATING_MW if gfm else None,
               slow_bess_mw=None if gfm else v12.SLOW_BESS_RATED_MW,
               fast_bess_mw=v12.FAST_BESS_RATED_MW,
               relays="scanned, not actuated",
               reconnect="none — islanded architecture (Track F)",
               andes_version=__import__("andes").__version__)
    try:
        ss = build_case(smr, scenario, ld, gfm)
        t, f, vb = v12.run_tds(ss, tf=tf, v_floor=0.0, h=H)
        rec["survived"] = True
        rec.update(metrics(ss, t, f, vb, t_ev, ld, a.case))
    except v12.TDSFailed as e:
        rec["survived"] = False
        rec["failure"] = str(e)
    except Exception as e:
        rec["survived"] = False
        rec["failure"] = f"{type(e).__name__}: {e}"
    rec["runtime_s"] = round(time.time() - t0, 1)
    out = a.out or f"Track F/f2a_{a.case}_{a.arm}.json"
    json.dump(rec, open(out, "w"), indent=1)
    print(json.dumps({k: v for k, v in rec.items()
                      if k not in ("load_tiers",)}, indent=1))
    print("->", out)


if __name__ == "__main__":
    main()
