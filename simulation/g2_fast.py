#!/usr/bin/env python3
"""
g2_fast.py -- Track G, sub-step G2 (2026-10-05): the fast-layer ladder.

For each (reactor, campus size), with the grid-forming inverter held at the
minimum the inverter ladder found for that point (g2_ladder.py), step the
fast layer (flywheel, grid-following, bus 8) across a ladder of ratings and
run the two load-swing scenarios on it:

  S1  synchronised job launch: a 2 s ramp of 37.5 % of IT capacity, then the
      collective oscillation (A4.2, sourced)
  S6  training -> inference transition: the stepped load drop (A4.2)

Their dyn_events come from the scenario builders through
campus_scale.scale_scenario, so they are the published events x K.  The
operating point is the scenario's own GPU level at `dyn_at_min`, with the
other tiers derived from it exactly as the load model does (cooling at its
steady-state ratio -- both instants follow >= 30 min of flat load, so the
130 s cooling lag has settled -- network per GPU, BOP).

PASS (decision G-4, read with D-4): NO protection operation -- the relay loop
(6-cycle UFLS, island signal, A4-e) records none AND the over-frequency element
(A4.0d) does not trip.  S6 is a load drop, so it can only fail on the second.

Differences from the sweep's dyn path, and why:
  * the grid-forming inverter is IN the island (build_9bus gfm_slow_mw), with
    the former's anti-windup and restoration installed after TDS.init -- the
    sweep of record has no former at all (F2-a);
  * tstep = 1/240 s, the grid-formed step (C2.3); the sweep's 1/30 s is only
    valid with a synchronous machine setting the reference.
"""
import os, sys, json, time, argparse, warnings, logging, contextlib
warnings.filterwarnings("ignore")
logging.disable(logging.ERROR)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np
import campus_scale as cs
import andes_v13 as v12
import andes_dyn as dyn
import andes_of as of_prot
import c2_1_former as cf
import smr_bess_sim_v13 as S

TSTEP = 1 / 240.0
FAST_LADDER = (0, 25, 50, 75, 100, 150)
SCEN = {"S1": S.scenario_1_training_surge, "S6": S.scenario_6_train_to_inference}
OUT = os.path.join(HERE, "Track G", "g2_fast.json")


def operating_point(sc):
    t_min = np.asarray(sc["t"], float) / 60.0
    i = int(np.clip(np.searchsorted(t_min, float(sc["dyn_at_min"])) - 2, 0, len(t_min) - 1))
    gpu = float(sc["gpu_mw"][i])
    cool = max(S.COOLING_MIN_MW * cs.K, gpu * S.COOLING_RATIO_BASE)
    net = S.compute_network_mw(gpu)
    bop = S.FACILITY_BOP_MW * cs.K
    return dict(gpu_mw=gpu, cool_mw=cool, net_mw=net, bop_mw=bop)


@contextlib.contextmanager
def _former_controls():
    orig = v12._attach_secondary_control

    def hooked(ss):
        orig(ss)
        if v12.former_model(ss) is not None:
            cf.install_former_controls(ss, h=TSTEP)
    v12._attach_secondary_control = hooked
    try:
        yield
    finally:
        v12._attach_secondary_control = orig


def run(smr, scen, gfm_mw, fast_mw):
    key = dict(smr=smr, halls=cs.N_HALLS, scen=scen, gfm_mw=float(gfm_mw),
               fast_mw=float(fast_mw))
    sc = cs.scale_scenario(SCEN[scen]())
    ev = sc["dyn_events"]
    ld = operating_point(sc)
    L = sum(ld.values())
    rated = float(v12.SMR_PARAMS[smr]["rated_mw"])
    excess = max(0.0, L - rated)
    if excess > 0 and gfm_mw <= 0:
        return dict(**key, load_mw=round(L, 2), outcome="infeasible", passed=False,
                    note="campus above reactor rating with no former to carry the excess")
    tf = dyn.horizon(ev, v12.BASE_MVA)
    old_fast = v12.FAST_BESS_RATED_MW
    old_slow = v12.SLOW_BESS_RATED_MW

    def _build(extra):
        ss = v12.build_9bus(smr, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"], ld["bop_mw"],
                            design="improved", extra_shunts=list(extra) + [dyn.DYN_SHUNT],
                            bess_dynamic=True, tes_dynamic=True,
                            gfm_slow_mw=(float(gfm_mw) if gfm_mw > 0 else None),
                            island_meters=True)
        if excess > 0:
            pv = ss.PV
            pv.p0.v[pv.idx.v.index("PV_SMR")] = round((L - excess) / v12.BASE_MVA, 5)
            pv.p0.v[pv.idx.v.index("PV_BESS_S")] = round(excess / v12.BASE_MVA, 5)
        v12.v10._apply_island(ss, t_island=dyn.ISLAND_T_S)
        dyn.apply_dyn_events(ss, ev, v12.BASE_MVA)
        return ss

    try:
        v12.FAST_BESS_RATED_MW = float(fast_mw)
        # gfm 0 means NO slow layer at all, exactly as the inverter ladder's
        # 0 rung -- not the catalogue's 150 MW grid-following fleet.
        v12.SLOW_BESS_RATED_MW = 0.0 if gfm_mw <= 0 else old_slow
        with _former_controls(), dyn._hush():
            t, f, vb, rev, info = v12.run_with_relays(_build, tf, L, ld["gpu_mw"],
                                                      h=TSTEP, return_signal=True)
        stages = [e["name"] for e in rev]
        f_isl_min = info.get("f_min_relay_hz")
        # D-4: EVERY protection operation fails the rung -- UFLS from the relay
        # loop, and over-frequency (A4.0d) scanned on the same trace the sweep
        # scans.  S6 is a load DROP and can only fail this way.
        of_ev, of_mg = of_prot.scan(t, f)
        stages += [f"OF_{e['stage']}" for e in of_ev]
        ok = not stages
        return dict(**key, load_mw=round(L, 2), pre_trip_former_mw=round(excess, 2),
                    outcome="pass" if ok else "fail", passed=ok,
                    relay_events=stages, of_margin_hz=of_prot.worst_margin(of_mg),
                    shed_mw=round(sum(e["shed_mw"] for e in rev), 2),
                    f_min_island=round(f_isl_min, 4) if f_isl_min else None,
                    margin_mhz=round((f_isl_min - 59.3) * 1000, 1) if f_isl_min else None,
                    f_max_rotor=round(float(np.nanmax(f)), 4),
                    vmin=round(float(np.min(vb)), 4))
    except v12.TDSFailed as e:
        return dict(**key, load_mw=round(L, 2), outcome="collapse", passed=False, error=str(e)[:120])
    except Exception as e:
        return dict(**key, load_mw=round(L, 2), outcome="error", passed=False,
                    error=f"{type(e).__name__}: {str(e)[:140]}")
    finally:
        v12.FAST_BESS_RATED_MW = old_fast
        v12.SLOW_BESS_RATED_MW = old_slow


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--reactor", required=True)
    ap.add_argument("--halls", required=True)
    ap.add_argument("--gfm", required=True, help="former MW per halls value, comma list aligned with --halls")
    ap.add_argument("--fast", default=",".join(map(str, FAST_LADDER)))
    ap.add_argument("--scen", default="S1,S6")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--stop-at-pass", dest="stop_at_pass", action="store_true",
                    help="ascending ladder; stop at the first passing rung")
    a = ap.parse_args()
    res = json.load(open(a.out)) if os.path.exists(a.out) else {}
    for h, g in zip([int(x) for x in a.halls.split(",")], [float(x) for x in a.gfm.split(",")]):
        cs.set_halls(h)
        for scen in a.scen.split(","):
            for fm in [float(x) for x in a.fast.split(",")]:
                k = f"{a.reactor}|{h}|{scen}|{g:.0f}|{fm:.0f}"
                if k in res:
                    if a.stop_at_pass and res[k]["passed"]:
                        break
                    continue
                ts = time.time()
                r = run(a.reactor, scen, g, fm); r["secs"] = round(time.time() - ts, 1)
                res[k] = r
                json.dump(res, open(a.out, "w"), indent=1)
                print(f"{k:28s} {r['outcome']:10s} relay={r.get('relay_events')} "
                      f"margin={r.get('margin_mhz')} fmax={r.get('f_max_rotor')} "
                      f"{r.get('error', r.get('note',''))} {r['secs']}s", flush=True)
                if a.stop_at_pass and r["passed"]:
                    break      # ascending ladder: the first pass is the minimum
    cs.set_halls(8)
