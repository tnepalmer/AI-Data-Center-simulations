#!/usr/bin/env python3
"""
Q13 — does anything in Track A move at a real solver step?

WHY THIS RUNS BEFORE C2-int, NOT AFTER

C2.3-a found that `andes_v13.run_tds` line 507 sets `ss.TDS.config.h`, a key
ANDES does not have, so the effective step has always been `config.tstep`'s
default of 1/30 s = 33.3 ms.  The fix lands at integration -- and `run_tds` is
what EVERY sweep calls, so integration makes the fix live across all of
Track A's 567-run results at once.

Two things make that worth measuring first:

  1. A4-b's table records S7 UFLS margins of **+8 and +21 mHz**.  C2.3
     measured nadir shifts up to **55 mHz** from the step change alone, on
     Track C cases.  Same order.  Nobody has checked whether Track A's
     margins move.
  2. **A6.0-a decides the reactor on S7** -- NuScale's entire lead over
     Natrium is that one scenario.  If the step fix moves those margins, a
     Track A headline decision moves with it.

So this is not a Track A errand; it is characterising the blast radius of a
Track C fix before shipping it.

METHOD

The production path, unchanged, versus the production path with ONE line
corrected.  `run_tds` is monkey-patched to set `config.tstep` instead of
`config.h` and to ASSERT the effective value after `init()` -- assert the
effective value, never the requested one, which is this defect family's only
reliable countermeasure (C2.3-a).

Both reactors that survive S7 are run.  BWRX-300 is excluded: its island
collapses in seconds either way, so it has no margin to move.  Note that
`run_tds` reads `GENROU.omega`, which is the C1 blocker -- but for NuScale and
Natrium the machine stays in service through the scram, so that signal is
legitimate here.  That is exactly the condition C2.0-a relied on when it left
`andes_v13.py` untouched until integration.

THE PREDICTION, MADE BEFORE THE RUNS

C2.3 showed the frequency axis was already adequately resolved at 33.3 ms
(nadirs moved <= 55 mHz) while the voltage axis was not.  Track A's margins
are +8 and +21 mHz.

  PREDICTED: the nadirs move by tens of mHz, and **at least one of the two
  UFLS margins changes sign or a verdict moves**, because a 55 mHz shift
  against an 8 mHz margin cannot be absorbed.

  FALSIFIABLE: if both margins hold their sign and no relay event appears or
  disappears, integration is a clean landing and the sweep economics question
  (8x cost at 1/240) can be decided on cost alone.
"""
import os, sys, json, time, warnings, logging
warnings.filterwarnings("ignore")
logging.disable(logging.ERROR)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import andes_v13 as v12

CKPT = "/root/c2/q13_step.json"
STEP_OLD = 1 / 30.0        # what every sweep has actually used
STEP_NEW = 1 / 240.0       # what Track C adopted (C2.3-a)

_orig_run_tds = v12.run_tds


def make_patched(step):
    """`run_tds` with the one line corrected: config.tstep, not config.h."""
    def run_tds_fixed(ss, tf=60.0, v_floor=0.5, h=None):
        ss.setup()
        ss.PFlow.run()
        if not ss.PFlow.converged:
            raise v12.TDSFailed("power flow did not converge")
        ss.TDS.config.tf = tf
        ss.TDS.config.tstep = step          # <-- THE FIX
        ss.TDS.config.fixt = True
        ss.TDS.init()
        eff = float(ss.TDS.h)
        assert abs(eff - step) < 1e-12, f"EFFECTIVE step {eff} != {step}"
        v12._unblock_reeca1_charging(ss)
        v12._attach_secondary_control(ss)
        ok = ss.TDS.run()
        if not ok:
            raise v12.TDSFailed("TDS did not converge")
        t_arr = np.array(ss.dae.ts.t)
        if len(t_arr) < 10 or t_arr[-1] < 0.95 * tf:
            raise v12.TDSFailed(f"TDS stopped early at t={t_arr[-1]:.2f}s")
        f_hz = v12._get_state_data(ss, ss.GENROU.omega).flatten() * v12.FN
        v_raw = v12._get_state_data(ss, ss.Bus.v)
        n = min(v_raw.shape[1], 9)
        vb = np.ones((len(t_arr), 9)); vb[:, :n] = v_raw[:, :n]
        if v_floor > 0 and np.nanmin(vb) < v_floor:
            raise v12.TDSFailed("voltage trace below floor")
        if np.any(~np.isfinite(f_hz)) or f_hz.min() < 40 or f_hz.max() > 80:
            raise v12.TDSFailed("frequency trace non-physical")
        return t_arr, f_hz, vb
    return run_tds_fixed


def s7(smr, step):
    v12.run_tds = make_patched(step)
    t0 = time.time()
    try:
        res, info = v12.run_s7_scram(smr)
    finally:
        v12.run_tds = _orig_run_tds
    if res is None:
        return dict(smr=smr, step_s=step, collapsed=True,
                    wall_s=round(time.time() - t0, 1))
    t, f, vb = res
    m = t >= 10.0
    nadir = float(np.min(f[m]))
    ev = info.get("relay_events", []) or []
    return dict(smr=smr, step_s=step, collapsed=False,
                nadir_hz=round(nadir, 4),
                margin_to_59_3_mhz=round(1000 * (nadir - 59.3), 2),
                margin_to_58_5_mhz=round(1000 * (nadir - 58.5), 2),
                relay_events=[e["name"] for e in ev],
                n_events=len(ev),
                settle_hz=round(float(f[-1]), 4),
                v_min_pu=round(float(np.nanmin(vb[m])), 4),
                reconnect_blocked=bool(info.get("reconnect_blocked", False)),
                wall_s=round(time.time() - t0, 1))


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "nuscale"
    D = json.load(open(CKPT)) if os.path.exists(CKPT) else {}
    for step, tag in ((STEP_OLD, "33.3ms"), (STEP_NEW, "4.17ms")):
        k = f"{which}_{tag}"
        if k in D:
            print("skip", k); continue
        r = s7(which, step)
        D[k] = r
        json.dump(D, open(CKPT, "w"), indent=1)
        if r.get("collapsed"):
            print(f"{k:22s} COLLAPSED  ({r['wall_s']}s)", flush=True)
        else:
            print(f"{k:22s} nadir {r['nadir_hz']:.4f}  "
                  f"margin->59.3 {r['margin_to_59_3_mhz']:+8.2f} mHz  "
                  f"events {r['relay_events']}  settle {r['settle_hz']:.4f}  "
                  f"Vmin {r['v_min_pu']:.4f}  ({r['wall_s']}s)", flush=True)

    a, b = D.get(f"{which}_33.3ms"), D.get(f"{which}_4.17ms")
    if a and b and not a.get("collapsed") and not b.get("collapsed"):
        dn = b["nadir_hz"] - a["nadir_hz"]
        print(f"\n  {which}:  d_nadir {1000*dn:+.2f} mHz   "
              f"margin {a['margin_to_59_3_mhz']:+.2f} -> {b['margin_to_59_3_mhz']:+.2f} mHz   "
              f"events {a['relay_events']} -> {b['relay_events']}   "
              f"{'*** VERDICT MOVED ***' if a['relay_events'] != b['relay_events'] else 'events unchanged'}")
