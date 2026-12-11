#!/usr/bin/env python3
"""
C3-relay — the stage-1-during-checkpoint case, actually simulated.

WHY THIS RUN EXISTS

C2.4 and C3 both reported the 250 MW inverter as failing the 58.7 MW
checkpoint, and both said so with an explicit caveat: **the harness never ran
the UFLS relay loop.**  A "fails" row meant *the nadir crosses 59.3 Hz and
stage 1 would pick up* -- NOT a simulated shed-and-recover.  The whole
"accept one UFLS stage during the checkpoint" branch of C3.0-a has therefore
rested on an assumption since 12 September, and it is the cheapest branch on
the C2.4 ladder, so it is the one most likely to be chosen.

WHAT THE RELAY ACTUALLY REQUIRES -- and this is the crux

`_scan_relay_events` (andes_v13.py) does not trip on a nadir.  It trips when
frequency is **continuously below 59.3 Hz for a full 0.100 s**:

    below = f < pickup
    ... if t[j] - t[i] >= delay:  t_pick = t[i] + delay

The 250 MW checkpoint row has a nadir of **59.2869 Hz -- 13.1 mHz below
pickup**, on a row whose own ripple is +/-25 mHz.  A 13 mHz dip at the bottom
of a transient is not obviously a 100 ms dwell.

THE PREDICTION, MADE BEFORE THE RUN

  PREDICTED: stage 1 does NOT pick up.  The excursion below 59.3 Hz is a
  transient dip around the nadir lasting well under 100 ms, and the
  restoration loop lifts the island back through 59.3 long before the relay's
  security delay expires.

  IF THAT IS RIGHT, the "accept a UFLS stage" branch does not exist -- there
  is no stage to accept.  The 250 MW inverter holds the checkpoint without
  shedding anything, C2.4's "fails" verdict is a property of the VERDICT RULE
  (nadir crossing) rather than of the protection system, and C2.1-a becomes a
  choice between 250 / 275 / 300 on measurement confidence and margin alone.

  FALSIFIABLE: if stage 1 does pick up, this run measures what it costs --
  25 MW shed off a 58.7 MW checkpoint (~43 % of the work in flight), whether
  stage 2 follows it, and where the island settles afterwards.

Either outcome changes C2.1-a, which is why this is the run to do first.
"""
import os, sys, json, warnings, logging
warnings.filterwarnings("ignore")
logging.disable(logging.ERROR)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import andes_v13 as v12, andes_base_v13 as v10
import c1_regf1 as c1, c2_freq as c2, c2_1_former as cf
import c2_a_revc as revc

TSTEP    = 1 / 240.0
T_EVENT  = 10.0
CKPT_MW  = 58.7
CKPT     = "/root/c2/c3_relay.json"
RELAY_SHUNTS = [f"Sh_{n}" for n, *_ in v12.UFLS_STAGES] + ["Sh_UV_GPU"]


def build(retain_mw, former_mw, t_shed_ms, extra_shunts):
    """Same construction as c2_1_shed.build, but with the relay shunts added
    so `_schedule_relay_events` has somewhere to put a shed, and with the
    C2-a Rev C parameter set applied."""
    ld = v10.LOAD_S7
    shed = max(0.0, ld["gpu_mw"] - retain_mw)
    ss = v12.build_9bus("bwrx300", ld["gpu_mw"], ld["cool_mw"], ld["net_mw"],
                        ld["bop_mw"], design="improved",
                        extra_shunts=["Sh_GPU"] + list(extra_shunts),
                        bess_dynamic=False, tes_dynamic=True,
                        ess_slow_mw=0.0, ess_fast_mw=0.0)
    c1.add_gfm_plant(ss, "BESS_S", host_bus=5, plant_bus=10, rated_mw=former_mw)
    g = ss.REGF1
    i = g.idx.v.index("REGF_BESS_S")
    g.wdrp.v[i] = cf.wdrp_sys(former_mw, cf.DROOP_DEV)
    g.dwmax.v[i] = 2 * np.pi * cf.DW_LIM_HZ
    g.dwmin.v[i] = -2 * np.pi * cf.DW_LIM_HZ
    g.Pmax.v[i] = 1.0
    g.Pmin.v[i] = -1.0
    g.rf.v[i] = 0.06                                   # C2-a Rev B
    g.Qdrp.v[i] = revc.qdrp_sys(former_mw)             # C2-a Rev C
    v12._add_storage_plant(ss, "BESS_F", host_bus=8, plant_bus=11,
                           rated_mw=v12.FAST_BESS_RATED_MW,
                           droop_ddn=v12.FAST_BESS_DROOP,
                           imax=v12.BESS_IMAX_FAST)
    v10._apply_island(ss, t_island=5.0)
    ss.add("Toggle", dict(idx="SCRAM_TG_TRIP", model="GENROU",
                          dev="GENROU_SMR", t=T_EVENT))
    if shed > 1e-6:
        v12._apply_load_shed(ss, shed, t=T_EVENT + t_shed_ms / 1000.0,
                             tag="C21", shunt_dev="Sh_GPU", pq_dev="PQ_GPU",
                             pq_base_mw=ld["gpu_mw"])
    return ss


def one_run(retain_mw, former_mw, t_shed_ms, events, tf, tstep=TSTEP):
    """One TDS with the already-detected relay events scheduled."""
    ss = build(retain_mw, former_mw, t_shed_ms, RELAY_SHUNTS)
    v12._schedule_relay_events(ss, events, gpu_mw=v10.LOAD_S7["gpu_mw"])
    c2.add_island_meters(ss)
    ss.setup()
    ss.PFlow.run()
    ss.TDS.config.tf = tf
    ss.TDS.config.tstep = tstep          # C2.3-a: the key ANDES actually reads
    ss.TDS.config.fixt = True
    ss.TDS.init()
    eff = float(ss.TDS.h)
    assert abs(eff - tstep) < 1e-12, f"EFFECTIVE step {eff} != {tstep}"
    v12._unblock_reeca1_charging(ss)
    v12._attach_secondary_control(ss)
    cf.install_former_controls(ss, h=tstep)
    ok = bool(ss.TDS.run())
    t = np.array(ss.dae.ts.t)
    bf = ss.BusFreq
    f = np.asarray(ss.dae.ts.get_data([bf.f]))[:, list(bf.idx.v).index("BF_ISL8")] * 60.0
    vb = np.asarray(ss.dae.ts.get_data([ss.Bus.v]))
    g = ss.REGF1
    pe = np.asarray(ss.dae.ts.get_data([g.Pe])).flatten() * v12.BASE_MVA
    return ok, t, f, vb, pe, float(g.Sn.v[0])


def dwell_below(t, f, thr, t_from=T_EVENT):
    """Longest continuous interval with f < thr after the event, and when it
    starts.  This is exactly what the relay's security delay tests."""
    m = t >= t_from
    tt, ff = t[m], f[m]
    below = ff < thr
    best, best_t0, i = 0.0, None, 0
    while i < len(tt):
        if below[i]:
            j = i
            while j < len(tt) and below[j]:
                j += 1
            dur = tt[min(j, len(tt) - 1)] - tt[i]
            if dur > best:
                best, best_t0 = dur, tt[i]
            i = j
        else:
            i += 1
    return best, best_t0


def relay_case(retain_mw=CKPT_MW, former_mw=250.0, t_shed_ms=20.0, tf=40.0,
               max_iter=v12.RELAY_MAX_ITER):
    """Fixed-point relay coupling, at the corrected step, on the C2-a former.

    Mirrors `v12.run_with_relays` -- one new event admitted per iteration,
    earliest first, so a stage-1 shed can prevent stage 2 from ever picking
    up -- but runs the TDS through this module so the solver step is actually
    applied and the former is the one C2 specified.
    """
    total = sum(v10.LOAD_S7.values())
    gpu = v10.LOAD_S7["gpu_mw"]
    events, iters = [], []
    for it in range(max_iter):
        ok, t, f, vb, pe, sn = one_run(retain_mw, former_mw, t_shed_ms, events, tf)
        m = t >= T_EVENT
        d1, d1t = dwell_below(t, f, 59.3)
        d2, d2t = dwell_below(t, f, 58.5)
        iters.append(dict(
            iteration=it, ok=ok, n_events_in=len(events),
            nadir_hz=round(float(np.min(f[m])), 4),
            final_hz=round(float(f[-1]), 4),
            dwell_below_59_3_ms=round(1000 * d1, 2),
            dwell_below_58_5_ms=round(1000 * d2, 2),
            relay_delay_ms=100.0,
            picks_up=bool(d1 >= 0.100),
            peak_pu=round(float(np.max(np.abs(pe[m]))) / sn, 4),
            v_min_pu=round(float(np.min(vb[m])), 4),
        ))
        new = v12._scan_relay_events(t, f, vb, total, gpu, events)
        print(f"  iter {it}: nadir {iters[-1]['nadir_hz']:.4f} "
              f"dwell<59.3 {iters[-1]['dwell_below_59_3_ms']:.1f} ms "
              f"(needs 100) -> {len(new)} new event(s) {[e['name'] for e in new]}",
              flush=True)
        if not new:
            return dict(converged=True, iterations=iters, events=events,
                        total_load_mw=round(total, 2), gpu_mw=gpu,
                        retain_mw=retain_mw, former_mw=sn, tf=tf)
        new.sort(key=lambda e: e["t"])
        events.append(new[0])
        events.sort(key=lambda e: e["t"])
    return dict(converged=False, iterations=iters, events=events,
                total_load_mw=round(total, 2), gpu_mw=gpu,
                retain_mw=retain_mw, former_mw=sn, tf=tf)


if __name__ == "__main__":
    D = json.load(open(CKPT)) if os.path.exists(CKPT) else {}
    cases = {
        "A_250_ckpt": dict(former_mw=250.0, retain_mw=CKPT_MW),
        "B_275_ckpt": dict(former_mw=275.0, retain_mw=CKPT_MW),
        "C_250_3halls": dict(former_mw=250.0, retain_mw=74.97),
    }
    for k, kw in cases.items():
        if k in D:
            print("skip", k); continue
        print(f"\n=== {k}  ({kw['former_mw']:g} MW inverter, "
              f"{kw['retain_mw']:g} MW retained) ===", flush=True)
        r = relay_case(**kw)
        D[k] = r
        json.dump(D, open(CKPT, "w"), indent=1)
        last = r["iterations"][-1]
        print(f"  -> converged={r['converged']} events={[e['name'] for e in r['events']]} "
              f"final {last['final_hz']:.4f} Hz", flush=True)
