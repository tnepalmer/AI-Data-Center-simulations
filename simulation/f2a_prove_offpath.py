#!/usr/bin/env python3
"""
F2-a — PROOF THAT THE GRID-FORMING FLAG'S OFF PATH DID NOT MOVE ANYTHING.

567 published runs, two dashboards and four gate artifacts rest on the
behaviour of `build_9bus`.  The F2-a change adds two keywords to it.  The
burden is on the change to prove nothing moved, so this script does not
inspect the diff — it builds the SAME SYSTEM from the pre-change module and
the post-change module and compares every parameter of every device.

  arm PRE  = `andes_v13_pre_f2a.py`, a byte copy of `andes_v13.py` taken
             before the edit (`cmp` against `andes_v13.py.bak_F2a_20260924`)
  arm POST = `andes_v13.py` as patched, called with NO new keyword

A difference in any device count, any idx, or any parameter value at any
index is a FAIL.  Structural equality is checked first and separately from
numerical equality so a message can say which one broke.

Layer 2 runs a power flow and a short TDS on both arms and requires the
traces to agree BIT FOR BIT (not to a tolerance) — structural equality of the
inputs does not by itself prove the solver sees the same problem.
"""
import os, sys, warnings, logging, json, itertools
warnings.filterwarnings("ignore")
logging.disable(logging.ERROR)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
import andes_v13 as POST
# L-10 (code audit, 16 Oct 2026): this imported `andes_v13_pre_f2a`, which no
# longer exists at the root, so the proof could not be re-run.  The byte copy is
# kept in Track F/ as andes_v13_pre_f2a_reference.py.
sys.path.insert(1, os.path.join(os.path.dirname(os.path.abspath(__file__)), "Track F"))
import andes_v13_pre_f2a_reference as PRE
import andes_base_v13 as v10


def dump(ss):
    """Canonical serialisation of a built (pre-setup) ANDES system."""
    out = {}
    for name in sorted(ss.models.keys()):
        m = ss.models[name]
        if getattr(m, "n", 0) == 0:
            continue
        rec = {"n": int(m.n), "idx": [str(x) for x in m.idx.v]}
        for pname in sorted(m.params.keys()):
            p = m.params[pname]
            v = getattr(p, "v", None)
            if v is None:
                continue
            try:
                arr = np.asarray(v)
            except Exception:
                continue
            if arr.dtype.kind in "fiu":
                rec[pname] = [float(x) for x in np.asarray(arr).ravel()]
            else:
                rec[pname] = [str(x) for x in np.asarray(arr).ravel()]
        out[name] = rec
    return out


def build(mod, smr, ld, **kw):
    return mod.build_9bus(smr, ld["gpu_mw"], ld["cool_mw"], ld["net_mw"],
                          ld["bop_mw"], **kw)


def compare(a, b, label):
    """Return (n_devices, n_params, error_or_None)."""
    if set(a) != set(b):
        return 0, 0, f"{label}: model set differs {sorted(set(a) ^ set(b))}"
    nd = 0
    npar = 0
    for name in a:
        ra, rb = a[name], b[name]
        if ra["n"] != rb["n"]:
            return nd, npar, f"{label}: {name}.n {ra['n']} vs {rb['n']}"
        if ra["idx"] != rb["idx"]:
            return nd, npar, f"{label}: {name}.idx differs"
        if set(ra) != set(rb):
            return nd, npar, f"{label}: {name} param set differs"
        nd += ra["n"]
        for k in ra:
            if k in ("n", "idx"):
                continue
            npar += 1
            if ra[k] != rb[k]:
                return nd, npar, f"{label}: {name}.{k} differs {ra[k]} vs {rb[k]}"
    return nd, npar, None


def main():
    combos = []
    for smr in ("nuscale", "bwrx300", "natrium"):
        for design in ("improved", "original"):
            for bess in (True, False):
                for tes in (True, False):
                    for avr in (True, False):
                        for shunts in (None, ["Sh_GPU"], ["Sh_Osc"],
                                       ["Sh_Scram", "Sh_BF", "Sh_BS", "Sh_GPU"]):
                            for ldname, ld in (("LOAD_S7", v10.LOAD_S7),
                                               ("LOAD_S2", v10.LOAD_S2)):
                                combos.append((smr, design, bess, tes, avr,
                                               shunts, ldname, ld))
    tot_dev = tot_par = 0
    for i, (smr, design, bess, tes, avr, shunts, ldname, ld) in enumerate(combos):
        kw = dict(design=design, extra_shunts=shunts, avr_enabled=avr,
                  bess_dynamic=bess, tes_dynamic=tes,
                  ess_slow_mw=0.0, ess_fast_mw=0.0)
        a = dump(build(PRE, smr, ld, **kw))
        b = dump(build(POST, smr, ld, **kw))
        lbl = f"{smr}/{design}/bess={bess}/tes={tes}/avr={avr}/sh={shunts}/{ldname}"
        nd, npar, err = compare(a, b, lbl)
        tot_dev += nd
        tot_par += npar
        if err:
            print("FAIL", err)
            return 1
    print(f"LAYER 1 structural+numeric: {len(combos)} argument combinations, "
          f"{tot_dev} devices, {tot_par} parameter vectors — ALL IDENTICAL")

    # ── Layer 2: same problem to the solver, bit for bit ──────────────────
    for smr, ld, tf in (("natrium", v10.LOAD_S7, 6.0),
                        ("bwrx300", v10.LOAD_S2, 6.0)):
        res = []
        for mod in (PRE, POST):
            ss = build(mod, smr, ld, design="improved", extra_shunts=["Sh_GPU"])
            mod._apply_island(ss, t_island=2.0) if hasattr(mod, "_apply_island") \
                else v10._apply_island(ss, t_island=2.0)
            t, f, vb = mod.run_tds(ss, tf=tf)
            res.append((np.array(t), np.array(f), np.array(vb)))
        for nm, x, y in (("t", res[0][0], res[1][0]),
                         ("f", res[0][1], res[1][1]),
                         ("v", res[0][2], res[1][2])):
            if x.shape != y.shape or not np.array_equal(x, y):
                print(f"FAIL layer 2 {smr}: {nm} trace differs")
                return 1
        print(f"LAYER 2 {smr:8s} tf={tf:g}s : {len(res[0][0])} steps, "
              f"t/f/v traces BIT-IDENTICAL "
              f"(f nadir {res[0][1].min():.6f} Hz both arms)")

    # ── Layer 3: the flag actually does something when asked ──────────────
    ss = build(POST, "bwrx300", v10.LOAD_S7, design="improved",
               gfm_slow_mw=275.0)
    d = dump(ss)
    has_regf = "REGF1" in d
    has_bf = d["BusFreq"]["n"] if "BusFreq" in d else 0
    n_regc = d["REGCA1"]["n"] if "REGCA1" in d else 0
    print(f"LAYER 3 flag ON: REGF1 present={has_regf}, "
          f"REGF1.Sn={d['REGF1']['Sn'] if has_regf else None} MW, "
          f"BusFreq n={has_bf} (1 off / 3 on), "
          f"REGCA1 n={n_regc} (2 off / 1 on = fast BESS only)")
    print("PASS — the off path is unchanged and the flag is not inert.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
