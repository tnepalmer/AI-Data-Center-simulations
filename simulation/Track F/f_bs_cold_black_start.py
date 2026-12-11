#!/usr/bin/env python3
"""
f_bs_cold_black_start.py -- F-bs (7 Oct 2026): can the grid-forming storage
black-start a DEAD campus with no reactor and no grid?

Question (F0-b, carried): "A cold black start -- reactor and grid both down --
must be energised from storage alone.  How large a load block can the
grid-forming inverter pick up, and does the G2 minimum inverter for each
reactor reach the full campus?"

Model (ANDES, the G5 grid-forming switch -- REGF1 former at bus 5 / plant bus 10,
1/240 s step, island BusFreq, GFM_LAST peak current):
  * build_9bus at a near-empty campus: 7 MW house/aux load (on the cooling bus) + ~3.8 MW of
    essential IT/network/cooling (the black-start "seed" load);
  * the former is dispatched to the seed load pre-event, the reactor to ~0;
  * t = 1 s: grid tie opened AND the reactor machine (GENROU) tripped -> the
    island is the former alone (the fast grid-FOLLOWING BESS is removed: it
    cannot form voltage and must not be credited in a cold start);
  * t = 10 s: one load block switched onto the GPU bus (Shunt g, i.e.
    constant-impedance -- see the inrush section of the record for why
    the rectifier/transformer inrush is handled analytically, not here).
Metrics: island-frequency nadir, dwell below 59.3 Hz (>= 0.1 s = UFLS stage 1
would operate), min bus voltage after the step, inverter peak |P| / rating
against the 1.2 pu verdict (GFM_LAST, taken over t >= 9 s only).

Sweep: former 50 / 100 / 150 / 200 / 275 MW x block 10 / 25 / 50 / 75 / 100 MW.
Then sequential pickup to the campus at the largest passing block.
Writes Track F/f_bs_results.json.
"""
import os, sys, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import numpy as np
from multiprocessing import Pool

FORMERS = [50, 100, 150, 200, 275]
BLOCKS = [10, 25, 50, 75, 100]
SEED = dict(gpu=1.0, cool=9.0, net=0.5, bop=0.3)     # 10.8 MW seed: 7 MW house/aux on the cooling
#   bus (L_BOP is sized for 0.3 MW and collapses to 0.47 pu with 7 MW on it), BOP 0.3, essential IT
T_ISL, T_STEP, TF = 1.0, 10.0, 30.0
UFLS_HZ, UFLS_DWELL = 59.3, 0.1


DROOP_BS = None     # set by the black-start-mode sensitivity (device-base droop)


def _build(former_mw, steps):
    import andes_v13 as v
    import andes_base_v13 as v10
    if DROOP_BS is not None:
        # gfm_wdrp_sys binds its droop default at import, so setting
        # GFM_DROOP_DEV alone is inert (the first pass of this sensitivity
        # was, and reproduced the 2 % grid exactly). Patch the function.
        v.gfm_wdrp_sys = lambda sn, droop_dev=None: DROOP_BS * v.BASE_MVA / sn
    v.GFM_SLOW_DEFAULT_MW = float(former_mw)
    v.FAST_BESS_RATED_MW = 0.0                     # grid-following: cannot form
    ss = v.build_9bus("bwrx300", SEED["gpu"], SEED["cool"], SEED["net"], SEED["bop"],
                      tes_dynamic=False, extra_shunts=["Sh_Step"])
    pv = ss.PV
    load = sum(SEED.values())
    pv.p0.v[pv.idx.v.index("PV_SMR")] = 0.001
    pv.p0.v[pv.idx.v.index("PV_BESS_S")] = round(load / v.BASE_MVA, 5)
    v10._apply_island(ss, t_island=T_ISL)
    ss.add("Toggle", dict(idx="BS_RX_DEAD", model="GENROU", dev="GENROU_SMR", t=T_ISL))
    cum = 0.0
    for i, (t, mw) in enumerate(steps):
        cum += mw
        ss.add("Alter", dict(idx=f"BS_{i}", model="Shunt", dev="Sh_Step", src="g",
                             method="=", amount=round(cum / v.BASE_MVA, 5), t=t))
    return v, ss


def metrics(v, ss, res, t0):
    t, f, vb = res
    k = np.searchsorted(t, t0 - 1.0)
    fk, tk = f[k:], t[k:]
    below = fk < UFLS_HZ
    dwell, run = 0.0, 0.0
    for i in range(1, len(tk)):
        run = run + (tk[i] - tk[i - 1]) if below[i] else 0.0
        dwell = max(dwell, run)
    sn = np.array([float(x) for x in ss.REGF1.Sn.v])
    pe = np.asarray(ss.dae.ts.get_data([ss.REGF1.Pe])).reshape(len(t), -1) * v.BASE_MVA
    peak = float((np.abs(pe[k:]) / sn).max())
    return dict(nadir_hz=round(float(fk.min()), 3), max_hz=round(float(fk.max()), 3),
                dwell_below_59p3_s=round(dwell, 3), vmin_pu=round(float(vb[k:, :9].min()), 3),
                peak_pu=round(peak, 3), settle_hz=round(float(f[-1]), 3))


def one(args):
    former, block = args
    out = dict(former_mw=former, block_mw=block)
    if block + sum(SEED.values()) > 1.0 * former:
        out.update(verdict="FAIL", reason="block + seed exceeds the continuous rating (no run)")
        return out
    try:
        v, ss = _build(former, [(T_STEP, block)])
        res = v.run_tds(ss, tf=TF, v_floor=0.3)
        m = metrics(v, ss, res, T_STEP)
        out.update(m)
        fails = []
        if m["dwell_below_59p3_s"] >= UFLS_DWELL: fails.append("UFLS")
        if m["peak_pu"] > 1.2: fails.append("overcurrent")
        if m["vmin_pu"] < 0.7: fails.append("GPU UV (<0.70 pu)")
        out.update(verdict="PASS" if not fails else "FAIL", reason=", ".join(fails))
    except Exception as e:
        out.update(verdict="FAIL", reason=f"did not converge: {e}"[:160])
    return out


SPACING_S = 30.0


def sequence(args):
    former, block, target = args
    steps, t, load = [], T_STEP, sum(SEED.values())
    while load < target - 0.5:
        b = min(block, target - load)
        steps.append((t, b)); load += b; t += SPACING_S
    out = dict(former_mw=former, block_mw=block, target_mw=target, n_blocks=len(steps),
               final_mw=round(load, 1), duration_s=round(t - SPACING_S - T_STEP, 1))
    try:
        v, ss = _build(former, steps)
        res = v.run_tds(ss, tf=t + 5.0, v_floor=0.3)
        m = metrics(v, ss, res, T_STEP)
        out.update(m)
        fails = []
        if m["dwell_below_59p3_s"] >= UFLS_DWELL: fails.append("UFLS")
        if m["peak_pu"] > 1.2: fails.append("overcurrent")
        if m["vmin_pu"] < 0.7: fails.append("GPU UV")
        out.update(verdict="PASS" if not fails else "FAIL", reason=", ".join(fails))
    except Exception as e:
        out.update(verdict="FAIL", reason=f"did not converge: {e}"[:160])
    return out


def droop_mode(args):
    global DROOP_BS
    DROOP_BS = args[2]
    r = one(args[:2]); r["droop_dev"] = args[2]
    return r


def main():
    t0 = time.time()
    if "--supp" in sys.argv:
        d = json.load(open(os.path.join(HERE, "f_bs_results.json")))
        d.pop("droop_mode", None)
        with Pool(2) as p:
            d["droop_mode"] = p.map(droop_mode, [(50, 25, 0.005), (100, 50, 0.005), (150, 75, 0.005),
                                                 (275, 100, 0.005), (50, 25, 0.0), (100, 50, 0.0)])
            d["sequence_275_75"] = p.map(sequence, [(275, 75, 250.0), (200, 50, 190.0)])[0]
        for r in d["droop_mode"] + [d["sequence_275_75"]]:
            print(r, flush=True)
        json.dump(d, open(os.path.join(HERE, "f_bs_results.json"), "w"), indent=1, default=float)
        return
    if "--seq-only" in sys.argv:
        d = json.load(open(os.path.join(HERE, "f_bs_results.json")))
        best = {int(k): v for k, v in d["best_block"].items()}
        seqs = [(f, best[f], min(0.95 * f, 250.0)) for f in FORMERS if best[f]]
        with Pool(2) as p:
            d["sequence"] = p.map(sequence, seqs)
            d["droop_mode"] = p.map(droop_mode, [(f, b, 0.005) for f in (50, 100, 275)
                                                 for b in (25, 50, 75, 100) if b + 10.8 <= f])
        d["sequence_spacing_s"] = SPACING_S
        for r in d["sequence"] + d["droop_mode"]:
            print(r, flush=True)
        json.dump(d, open(os.path.join(HERE, "f_bs_results.json"), "w"), indent=1, default=float)
        return
    cases = [(f, b) for f in FORMERS for b in BLOCKS]
    with Pool(2) as p:
        grid = p.map(one, cases)
    for r in grid:
        print(r, flush=True)
    best = {}
    for f in FORMERS:
        ok = [r["block_mw"] for r in grid if r["former_mw"] == f and r["verdict"] == "PASS"]
        best[f] = max(ok) if ok else None
    seqs = []
    for f in FORMERS:
        if best[f]:
            target = min(0.95 * f, 250.0)           # campus at 8 halls 249.97 MW
            seqs.append((f, best[f], target))
    with Pool(2) as p:
        seq = p.map(sequence, seqs)
    for r in seq:
        print(r, flush=True)
    json.dump(dict(seed_mw=sum(SEED.values()), grid=grid, best_block=best, sequence=seq,
                   runtime_s=round(time.time() - t0)),
              open(os.path.join(HERE, "f_bs_results.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
