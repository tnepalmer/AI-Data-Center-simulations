#!/usr/bin/env python3
"""
g2_ladder.py -- Track G, sub-step G2 (2026-10-05): the inverter ladder.

Decision G-9 (Nathan, 5 Oct): G2 is a SIZE-LADDER SWEEP, not a bisection
solver.  For each (reactor, campus size) the grid-forming inverter is stepped
across a ladder of ratings and the scram transient is run at each; the minimum
is read off the curve where it first passes.  The whole margin-vs-rating curve
is kept, so it can be plotted.

WHAT ONE CASE IS
  The C2.4 harness (c2_4_sweep.build/run) generalised three ways:
    1. campus size  -- the LOAD_S7 island scaled by campus_scale.K, and the
                       A1.5 checkpoint floor (58.7 MW at 8 halls) with it;
    2. reactor      -- BWRX-300 trips its turbine (A5.2); NuScale and Natrium
                       keep a capped machine (VMAX = post_scram_frac x the
                       reactor's PRE-EVENT output), exactly as _apply_scram_v12;
    3. above rating -- when the campus exceeds the reactor (decision G-7), the
                       former carries the excess BEFORE the trip, set in its
                       power-flow initialisation.  Without this the reactor's
                       set-point sits above its own rating (G1 handoff #2).
  Everything else is C2.4: former at the ESS bus on the C2-a Rev C parameter
  set with anti-windup and restoration (install_former_controls), fast layer
  grid-following at its default, islanded at t = 5 s, scram at t = 10 s, the
  post-scram shed by direct transfer trip at t + 20 ms (decision D-2),
  tstep = 1/240 s (C2.3), tf = 25 s.

  The SHED (what the DTT drops at t + 20 ms) follows the design per reactor:
    BWRX-300          everything above the checkpoint floor  (C-P1, D0-c)
    NuScale, Natrium  the A4-c-3 post-scram deficit,  L - P_rated_post - P_TES,
                      clamped to [0, GPU]  -- the campus stays up

THE PASS TEST (decision G-4, the C2.4 / D-1 criterion)
  current:   every former within 1.20 pu of its own rating
  frequency: island-frequency nadir above the 59.3 Hz UFLS stage-1 pickup by
             MORE than the measured ripple (half its peak-to-peak over the last
             5 s).  A nadir inside the ripple is UNCALLABLE and counts as a fail.
  The anchor (G2 exit): BWRX-300, 8 halls -> 250 MW uncallable, 275 MW passes.

ARCHITECTURE (G-2)
  S7a runs islanded in both architectures by construction (decision A4-a: the
  dynamic scenarios are evaluated islanded), so the inverter ladder is the same
  in A and B.  What differs between the architectures is ENERGY -- the battery
  rides through alone in B and only bridges to grid import in A -- and that is
  computed in g2_energy, not here.

ENV / ARGS
  python g2_ladder.py --reactors bwrx300 --halls 8 --ratings 250,275
  results checkpoint to Track G/g2_ladder.json after every case (resumable)
"""
import os, sys, json, time, argparse, warnings, logging
warnings.filterwarnings("ignore")
logging.disable(logging.ERROR)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np
import campus_scale as cs
import andes_base_v13 as v10
import andes_v13 as v12
import c1_regf1 as c1
import c2_freq as c2
import c2_1_former as cf

BASE, FN, ILIM = v12.BASE_MVA, v12.FN, cf.ILIM_PU
TSTEP = 1 / 240.0
TF = 25.0
CKPT_8H = 58.7          # A1.5 checkpoint floor at 8 halls, MW at the rack PDU.  A1.9-d (14 Oct 2026):
                        # RECTIFIER_EFF = 1.0 and the GPU bus is 199.9 MW, so 58.7 is on the bus's own
                        # basis.  The audit's 58.7 / 0.945 = 62.1 (14 Oct, earlier) is withdrawn.
T_SHED_MS = 20.0        # D-2
PICKUP = 59.3
LADDER = tuple(range(150, 425, 25))
LOW_RUNGS = (0, 25, 50, 75, 100, 125)   # only for reactors that keep a machine
OUT = os.path.join(HERE, "Track G", "g2_ladder.json")


def _loads():
    return {k: v * cs.K for k, v in v10.LOAD_S7.items()}


def _unit_trips(p):
    """The sizing event is S7a: the LARGEST GENERATING UNIT trips.  True when
    that leaves no machine of the plant on the bus -- BWRX-300 always, and
    Natrium under R-1 (its one turbine-generator is the unit)."""
    return (not p.get("turbine_survives_scram", True)
            or p.get("scram_is_electrical_event", True) is False)


def _shed_mw(smr, ld, retain_mw):
    p = v12.SMR_PARAMS[smr]
    L = sum(ld.values())
    if _unit_trips(p):
        return max(0.0, ld["gpu_mw"] - retain_mw), "checkpoint"
    p_gen = float(p.get("post_scram_frac", 0.0)) * float(p["rated_mw"])
    p_tes = v12.TES_RATED_MW if (p.get("has_tes") and v12.TES_RATED_MW >= 1.0) else 0.0
    return float(np.clip(L - p_gen - p_tes, 0.0, ld["gpu_mw"])), "A4-c-3 deficit"


def build(smr, total_mw, t_shed_ms=T_SHED_MS):
    ld = _loads()
    L = sum(ld.values())
    p = v12.SMR_PARAMS[smr]
    rated = float(p["rated_mw"])
    retain = CKPT_8H * cs.K
    shed, shed_basis = _shed_mw(smr, ld, retain)
    excess = max(0.0, L - rated)            # G-7: the former carries it pre-trip
    ss = v12.build_9bus(smr, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"], ld["bop_mw"],
                        design="improved", extra_shunts=["Sh_GPU"], bess_dynamic=False,
                        tes_dynamic=True, ess_slow_mw=0.0, ess_fast_mw=0.0)
    if total_mw > 0:
        c1.add_gfm_plant(ss, "BESS_S", host_bus=5, plant_bus=10, rated_mw=total_mw)
        g = v12.former_model(ss)
        i = g.idx.v.index("REGF_BESS_S")
        g.wdrp.v[i] = cf.wdrp_sys(total_mw, cf.DROOP_DEV)
        g.dwmax.v[i] = 2 * np.pi * cf.DW_LIM_HZ
        g.dwmin.v[i] = -2 * np.pi * cf.DW_LIM_HZ
        g.Pmax.v[i], g.Pmin.v[i] = 1.0, -1.0
        g.rf.v[i] = 0.06
    # total_mw == 0: NO grid-forming inverter -- the island is the surviving
    # machine plus the grid-following fast layer.  Only meaningful for the
    # reactors that keep a machine; for BWRX-300 it is the C1 null case.
    v12._add_storage_plant(ss, "BESS_F", 8, 11, v12.FAST_BESS_RATED_MW,
                           v12.FAST_BESS_DROOP, imax=v12.BESS_IMAX_FAST)
    gen_mw = L - excess
    if excess > 0 and total_mw <= 0:
        raise ValueError("above-rating campus with no former: nothing can carry the excess")
    if excess > 0:
        pv = ss.PV
        for _sfx, _sh in v12.reactor_machines(smr):              # R-2: NuScale is two machines
            pv.p0.v[pv.idx.v.index(f"PV_{_sfx}")] = round(gen_mw * _sh / BASE, 5)
        pv.p0.v[pv.idx.v.index("PV_BESS_S")] = round(excess / BASE, 5)
    v10._apply_island(ss, t_island=5.0)
    t0 = 10.0
    if _unit_trips(p):
        ss.add("Toggle", dict(idx="SCRAM_TG_TRIP", model="GENROU", dev="GENROU_SMR", t=t0))
    elif v12.R_TRIP_LIKE_FOR_LIKE and smr == "nuscale":
        # R-2: one module's machine trips; the three-module machine stays
        ss.add("Toggle", dict(idx="SCRAM_M4_TRIP", model="GENROU", dev="GENROU_M4", t=t0))
    else:
        frac = float(p.get("post_scram_frac", 0.0))
        gen_pu = gen_mw / BASE
        sn_m = v12.machine_sn(p)
        ss.add("Alter", dict(idx="SCRAM_vmax", model="TGOV1N", dev="GOV_SMR",
                             src="VMAX", method="=", amount=round(max(0.01, frac * gen_pu), 5),
                             t=t0))
        R_sys = p["R"] * BASE / sn_m
        ss.add("Alter", dict(idx="SCRAM_wref", model="TGOV1N", dev="GOV_SMR",
                             src="wref0", method="=",
                             amount=round(1.0 - (1.0 - frac) * gen_pu * R_sys, 5), t=t0))
    if shed > 1e-6:
        v12._apply_load_shed(ss, shed, t=t0 + t_shed_ms / 1000.0, tag="G2",
                             shunt_dev="Sh_GPU", pq_dev="PQ_GPU", pq_base_mw=ld["gpu_mw"])
    meta = dict(load_mw=round(L, 2), gpu_mw=round(ld["gpu_mw"], 2), shed_mw=round(shed, 2),
                shed_basis=shed_basis, retain_ckpt_mw=round(retain, 2),
                pre_trip_former_mw=round(excess, 2), reactor_pre_trip_mw=round(gen_mw, 2))
    return ss, meta


def run(smr, total_mw, t_shed_ms=T_SHED_MS, tf=TF, tstep=TSTEP):
    key = dict(smr=smr, halls=cs.N_HALLS, mw=float(total_mw), shed_ms=t_shed_ms)
    meta = {}
    try:
        ss, meta = build(smr, total_mw, t_shed_ms)
        c2.add_island_meters(ss)
        ss.setup()
        ss.PFlow.run()
        if not ss.PFlow.converged:
            return dict(**key, **meta, outcome="power flow", passed=False)
        ss.TDS.config.tf = tf
        ss.TDS.config.tstep = tstep
        ss.TDS.config.fixt = True
        ss.TDS.init()
        v12._unblock_reeca1_charging(ss)
        v12._attach_secondary_control(ss)
        cf.install_former_controls(ss, h=tstep)
        if not ss.TDS.run():
            return dict(**key, **meta, outcome="collapse", passed=False)
        t = np.array(ss.dae.ts.t)
        if t[-1] < 0.95 * tf:
            return dict(**key, **meta, outcome=f"stopped {t[-1]:.1f}s", passed=False)
        g = v12.former_model(ss)
        if g is not None:
            sn = np.array([float(x) for x in g.Sn.v])
            pe = np.asarray(ss.dae.ts.get_data([g.Pe])).reshape(len(t), -1) * BASE
        else:                                   # no former: current verdict is vacuous
            sn = np.array([1.0]); pe = np.zeros((len(t), 1))
        V = np.asarray(ss.dae.ts.get_data([ss.Bus.v]))[:, :9]
        bf = ss.BusFreq
        f = np.asarray(ss.dae.ts.get_data([bf.f]))[:, list(bf.idx.v).index("BF_ISL8")] * FN
        m = t >= 10.0
        tm, pm, fm, Vm = t[m], pe[m], f[m], V[m]
        s = tm >= tm[-1] - 5.0
        nadir = float(np.min(fm)); fmax = float(np.max(fm))
        ripple_pp = float(np.ptp(fm[s]))
        peak_pu = float((np.max(np.abs(pm), axis=0) / sn).max())
        margin = (nadir - PICKUP) * 1000.0
        half = ripple_pp * 500.0
        cur = v12.former_current(ss, g, t) if g is not None else {}
        if cur.get("limit_in_loop"):
            # FP-3: the limit is a control in the run; the test is that it HELD
            # (current within 1.2 pu once the first 100 ms at the limit pass) --
            # an undersized former that cannot hold collapses or fails frequency
            ok_i = cur["i_after_100ms_pu"] <= ILIM * 1.005
        else:
            ok_i = peak_pu <= ILIM
        callable_ = abs(margin) > half
        ok_f = margin > half
        return dict(**key, **meta,
                    outcome=("pass" if (ok_i and ok_f) else
                             "uncallable" if (ok_i and not callable_) else "fail"),
                    passed=bool(ok_i and ok_f),
                    fails_on=("" if (ok_i and ok_f) else
                              ("current+frequency" if not (ok_i or ok_f) else
                               "current" if not ok_i else "frequency")),
                    nadir=round(nadir, 4), f_max=round(fmax, 4),
                    margin_mhz=round(margin, 1), ripple_half_mhz=round(half, 1),
                    peak_pu=round(peak_pu, 4),
                    **{k: (round(v, 4) if isinstance(v, float) else v) for k, v in cur.items()},
                    peak_total_mw=round(float(np.max(np.abs(pm).sum(axis=1))), 2),
                    vmin=round(float(np.min(Vm)), 4), vmax=round(float(np.max(Vm)), 4))
    except Exception as e:
        return dict(**key, **meta, outcome="error", passed=False, error=str(e)[:160])


def minimum(rows):
    """Smallest rating that passes AND above which nothing fails (a pass
    sitting below a fail is a non-monotone curve and is reported, not used)."""
    rows = sorted(rows, key=lambda r: r["mw"])
    for k, r in enumerate(rows):
        if r["passed"] and all(x["passed"] for x in rows[k:]):
            return r["mw"]
    return None


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--reactors", default="bwrx300")
    ap.add_argument("--halls", default="8")
    ap.add_argument("--ratings", default=",".join(map(str, LADDER)))
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--budget", type=float, default=1e9)
    a = ap.parse_args()
    res = json.load(open(a.out)) if os.path.exists(a.out) else {}
    t0 = time.time()
    for h in [int(x) for x in a.halls.split(",")]:
        cs.set_halls(h)
        for smr in a.reactors.split(","):
            for mw in [float(x) for x in a.ratings.split(",")]:
                k = f"{smr}|{h}|{mw:.0f}"
                if k in res:
                    continue
                if time.time() - t0 > a.budget:
                    print("-- budget reached; re-run to resume", flush=True); sys.exit(0)
                ts = time.time()
                r = run(smr, mw); r["secs"] = round(time.time() - ts, 1)
                res[k] = r
                json.dump(res, open(a.out, "w"), indent=1)
                print(f"{k:22s} {r['outcome']:10s} margin={r.get('margin_mhz')} "
                      f"+-{r.get('ripple_half_mhz')} peak={r.get('peak_pu')} "
                      f"shed={r.get('shed_mw')} pre={r.get('pre_trip_former_mw')} "
                      f"{r.get('error','')}", flush=True)
    cs.set_halls(8)
