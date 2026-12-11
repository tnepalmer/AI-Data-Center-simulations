#!/usr/bin/env python3
"""
C2.0 — island frequency measurement, and reconciling C1's steady state.

WHY THIS EXISTS
  andes_v13.run_tds reports f = GENROU.omega * fn.  Once the synchronous
  machine is tripped (BWRX-300 on any scram, per A5.2) that is a disconnected
  rotor coasting on its own equations -- it reads ~60 Hz regardless of what the
  island does.  C1 found this.  C2.0 replaces the measurement for Track C and
  adds the guard that would have caught it.

SCOPE -- deliberately NOT a change to andes_v13.py.
  andes_v13 is under the 19-check gate and the W5 freeze is Mon 21 Sep.  In
  every case A6.0 runs, the machine is either in service (GENROU.omega is a
  fine proxy) or the run has diverged, so switching the signal there would
  move numbers for no gain before the freeze.  Track C code measures the
  island itself; integration into andes_v13 is earned by C2.

WHAT IS MEASURED
  * f_bus8   -- BusFreq on the GPU load bus.  THE island frequency.
  * f_bus1   -- BF_SMR, the BusFreq build_9bus already puts on the SMR bus.
  * f_genrou -- what run_tds would have reported (for the side-by-side).
  * the REGF1 internals that decide where the island settles:
      Pe, Psen_y, Psig_y, PIplim_y, PIplim_xi, dw_y
    ANDES REGF1's droop is   dw = w0 * wdrp * (PIplim_y - Psen_y)
    limited to [dwmin, dwmax] = [-75, +75] rad/s  (= +/-11.94 Hz) by default.
"""
import os, sys, warnings, logging, argparse, json
warnings.filterwarnings("ignore")
logging.disable(logging.ERROR)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import andes_v13 as v12
import c1_regf1 as c1

FN = v12.FN
W0 = 2 * np.pi * FN


def add_island_meters(ss):
    """BusFreq on the GPU bus (8) and the ESS bus (5).  Must precede setup().
    Idempotent: under R-8 build_9bus has already added them."""
    have = set()
    if hasattr(ss, "BusFreq") and getattr(ss.BusFreq, "n", 0):
        have = {str(x) for x in ss.BusFreq.idx.v}
    if "BF_ISL8" not in have:
        ss.add("BusFreq", dict(idx="BF_ISL8", bus=8, fn=FN))
    if "BF_ISL5" not in have:
        ss.add("BusFreq", dict(idx="BF_ISL5", bus=5, fn=FN))


def _series(ss, var, col=0):
    a = np.asarray(ss.dae.ts.get_data([var]))
    a = a.reshape(-1, 1) if a.ndim == 1 else a
    return a[:, col] if a.shape[1] > col else a[:, 0]


def _col(model, idx):
    return list(model.idx.v).index(idx)


def run_island(ss, tf=40.0, h=1 / 240.0, v_floor=0.5):
    """Same solve sequence as andes_v13.run_tds, but returns the island's own
    frequency and the REGF1 internals.  Raises v12.TDSFailed like run_tds."""
    add_island_meters(ss)
    ss.setup()
    ss.PFlow.run()
    if not ss.PFlow.converged:
        raise v12.TDSFailed("power flow did not converge")
    ss.TDS.config.tf = tf
    ss.TDS.config.h = h
    ss.TDS.config.fixt = True
    ss.TDS.init()
    v12._unblock_reeca1_charging(ss)
    v12._attach_secondary_control(ss)
    if not ss.TDS.run():
        raise v12.TDSFailed("TDS did not converge")
    t = np.array(ss.dae.ts.t)
    if len(t) < 10 or t[-1] < 0.95 * tf:
        raise v12.TDSFailed(f"TDS stopped early at t={t[-1]:.2f}s of {tf}s")

    bf = ss.BusFreq
    out = dict(
        t=t,
        f_bus8=_series(ss, bf.f, _col(bf, "BF_ISL8")) * FN,
        f_bus5=_series(ss, bf.f, _col(bf, "BF_ISL5")) * FN,
        f_bus1=_series(ss, bf.f, _col(bf, "BF_SMR")) * FN,
        f_genrou=_series(ss, ss.GENROU.omega) * FN,
        vmin=float(np.min(np.asarray(ss.dae.ts.get_data([ss.Bus.v]))[t >= 10.0][:, :9])),
    )
    if ss.REGF1.n:
        g = ss.REGF1
        sn = float(g.Sn.v[0]) / v12.BASE_MVA    # system-base pu -> device-base pu
        for name in ("Pe", "Psen_y", "Psig_y", "PIplim_y", "PIplim_xi", "dw_y"):
            out[name] = _series(ss, getattr(g, name))
        out["P_gfm_mw"] = out["Pe"] * v12.BASE_MVA
        out["gfm_sn_mw"] = float(g.Sn.v[0])
        out["dwmin"] = float(g.dwmin.v[0]); out["dwmax"] = float(g.dwmax.v[0])
    v = np.asarray(ss.dae.ts.get_data([ss.Bus.v]))[:, :9]
    if v_floor > 0 and np.nanmin(v) < v_floor:
        raise v12.TDSFailed(f"voltage below {v_floor} pu (min={np.nanmin(v):.3f})")
    return out


def summarize(r, t0=10.0):
    t = r["t"]; m = t >= t0
    s = dict(
        nadir_bus8=float(np.min(r["f_bus8"][m])),
        end_bus8=float(r["f_bus8"][-1]),
        end_bus1=float(r["f_bus1"][-1]),
        end_genrou=float(r["f_genrou"][-1]),
        genrou_span=float(np.ptp(r["f_genrou"][m])),
        vmin=r["vmin"],
    )
    if "Pe" in r:
        s.update(P_gfm_end_mw=float(r["P_gfm_mw"][-1]),
                 P_gfm_max_mw=float(np.max(r["P_gfm_mw"][m])),
                 P_gfm_min_mw=float(np.min(r["P_gfm_mw"][m])),
                 dw_end_hz=float(r["dw_y"][-1]) / (2 * np.pi),
                 dw_limit_hz=r["dwmin"] / (2 * np.pi),
                 dw_at_limit=bool(abs(r["dw_y"][-1] - r["dwmin"]) < 1e-3
                                  or abs(r["dw_y"][-1] - r["dwmax"]) < 1e-3),
                 PIplim_xi_end=float(r["PIplim_xi"][-1]),
                 Psen_end=float(r["Psen_y"][-1]),
                 Psig_end=float(r["Psig_y"][-1]))
    return s


# ─────────────────────────────────────────────────────────────────────────────
#  THE GUARD — written before the fix is trusted
# ─────────────────────────────────────────────────────────────────────────────
STEP_MW = 25.0        # one hall block is 24.99 MW -- the natural island step
STEP_T = 25.0
MIN_RESPONSE_HZ = 0.02


def guard_case(smr="bwrx300", retain_mw=0.0):
    """Machine-out grid-formed island + a 25 MW load step at t=25 s on bus 8."""
    ss = c1.build_retained(smr, retain_mw, gfm=True)
    ss.add("PQ", dict(idx="PQ_STEP", bus=8, p0=STEP_MW / v12.BASE_MVA, q0=0.0,
                      u=0))
    ss.add("Toggle", dict(idx="STEP_ON", model="PQ", dev="PQ_STEP", t=STEP_T))
    return ss


def check_island_freq_responds(smr="bwrx300"):
    """PASS iff the reported island frequency moves on a load step with the
    machine out -- and the old GENROU.omega signal is shown NOT to, so the
    guard is proven to discriminate rather than merely pass."""
    r = run_island(guard_case(smr), tf=40.0)
    t = r["t"]
    pre = (t > STEP_T - 2.0) & (t < STEP_T)
    post = (t > STEP_T) & (t < STEP_T + 10.0)
    d_new = float(np.max(np.abs(r["f_bus8"][post] - np.mean(r["f_bus8"][pre]))))
    d_old = float(np.max(np.abs(r["f_genrou"][post] - np.mean(r["f_genrou"][pre]))))
    return dict(passed=d_new > MIN_RESPONSE_HZ and d_old < MIN_RESPONSE_HZ,
                bus8_response_hz=d_new, genrou_response_hz=d_old,
                threshold_hz=MIN_RESPONSE_HZ)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--smr", default="bwrx300")
    ap.add_argument("--tf", type=float, default=40.0)
    ap.add_argument("--retain", type=float, nargs="*", default=[0.0, 100.0, 190.0])
    ap.add_argument("--guard", action="store_true")
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    res = {}
    if a.guard:
        g = check_island_freq_responds(a.smr)
        print("GUARD island_freq_responds:", json.dumps(g, indent=1))
        res["guard"] = g
    for rm in a.retain:
        try:
            s = summarize(run_island(c1.build_retained(a.smr, rm, gfm=True), tf=a.tf))
        except v12.TDSFailed as e:
            s = dict(collapsed=str(e))
        res[f"retain_{rm:g}"] = s
        print(f"\nretain {rm:5.0f} MW  tf={a.tf:.0f}s")
        for k, v in s.items():
            print(f"   {k:16s} {v}")
    if a.json:
        json.dump(res, open(a.json, "w"), indent=1)
