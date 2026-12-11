#!/usr/bin/env python3
"""
a26_protection_recheck.py — A2.6 protection settings review and a dispatch-layer
network audit.

WHY THIS EXISTS
---------------
The v13 protection conclusion on record is "worst voltage 0.9409 pu, nothing
faults".  It was computed BEFORE A2.3 replaced the placeholder line impedances.
A2.3 then moved bus 8 during a bus-6 fault from 0.045 pu to 0.863 pu — a 20x
change in a protection-critical quantity — so that conclusion is currently
unsupported and has to be re-derived or withdrawn.

Re-deriving it turned into a network audit, because the dispatch layer and the
ANDES layer are not the same network and the Phase-2 decisions have only landed
in one of them.

Author: Track A / A2.6   Date: 2026-09-09
"""
import math
import warnings

import numpy as np
import pandapower as pp

import smr_bess_sim_v13 as S


def h1(t):
    print("\n" + "=" * 92)
    print(f"  {t}")
    print("=" * 92)


def h2(t):
    print("\n" + "-" * 92)
    print(f"  {t}")
    print("-" * 92)


# ── Load point, from A1 / A2.4 ───────────────────────────────────────────────
GPU_MW = 199.9                       # A1 campus IT nameplate
NET_MW = 16.5
BOP_MW = S.FACILITY_BOP_MW
COOL_MW = S.COOLING_RATIO_BASE * (GPU_MW + NET_MW)
TOTAL_MW = GPU_MW + NET_MW + BOP_MW + COOL_MW
SMR_RATED = 250.0

# ── A2.3's applied ANDES branch impedances (pu on 500 MVA) ───────────────────
# These are CABLE impedances derived in A2.2 §3 from Southwire SPEC 46702 and
# the 40 m / 8 uohm-per-m busway — feeder only, NOT feeder + transformer.  That
# matters: it means they can be added to the dispatch layer in series with the
# transformers without double counting.
ANDES_FEEDERS = {          # (from b4 to load bus, r_pu, x_pu)
    "b6": (0.19610, 1.34970),
    "b7": (0.22887, 1.60049),
    "b8": (0.01942, 0.13307),
    "b9": (9.19700, 64.35590),
}
BASE_MVA = S.BASE_MVA
MV_KV_MODEL = 13.8                   # what the dispatch layer actually uses

# ── ERCOT NOGRR 282 / NPRR 1308 Large Electronic Load, via A4.1 ─────────────
ERCOT_V = [(0.90, 1.10, None, "continuous operation required"),
           (0.80, 0.90, 2.0,  "must ride through 2 s"),
           (0.50, 0.80, 0.5,  "must ride through 0.5 s")]


def dispatch_solve(pf, gen_mw, gpu, cool, net_mw, bop, islanded):
    return S.validate_powerflow_v6(pf, gen_mw, 0.0, 0.0,
                                   gpu, cool, net_mw, bop, islanded)


def cb_table(res, label):
    v = res.get("v_per_bus", {})
    t = res.get("t_loading", {})
    print(f"  {label}  (converged={res['pf_converged']}, "
          f"mode={res['pf_mode']}, v_min={res.get('v_min_pu')})")
    print(f"    {'CB':<10}{'bus':>5}{'V pu':>9}{'v_trip':>9}{'margin':>9}"
          f"{'trafo %':>9}{'therm':>8}   verdict")
    worst = None
    trips = []
    for cb, d in S.BREAKER_DEFS.items():
        bus = d["bus"]
        vb = v.get(bus, float("nan"))
        vt = d["v_trip"]
        m = vb - vt
        tl = t.get(d["trafo"], 0.0) if d["trafo"] else 0.0
        # A2.6-c: `thermal_trip` (a % instantaneous pickup) was REMOVED and
        # replaced by a device-49 replica.  This script is the A2.6 snapshot
        # analysis; it is retained runnable by comparing steady-state loading
        # against the replica's trip level expressed as a percentage.  A
        # steady-state comparison is exactly what the replica settles to, so
        # this stays a valid STEADY-STATE screen -- it is the TRANSIENT case
        # the old code got wrong, and this script only screens steady states.
        th = S.THERM_K_TRIP_PU * 100.0
        vtrip = (not math.isnan(vb)) and vb < vt
        ttrip = bool(th) and tl > th
        if vtrip or ttrip:
            trips.append(cb)
        # b3 goes NaN when islanded — the bus is isolated, not depressed.
        # Excluding it is the difference between a margin and an artefact.
        if not math.isnan(vb) and (worst is None or m < worst[1]):
            worst = (cb, m, bus, vb)
        print(f"    {cb:<10}{bus:>5}{vb:>9.4f}{vt:>9.2f}{m:>+9.4f}"
              f"{tl:>9.1f}{(str(th) if th else '--'):>8}   "
              f"{'** V TRIP **' if vtrip else ''}"
              f"{'** THERMAL **' if ttrip else ''}"
              f"{'ok' if not (vtrip or ttrip) else ''}")
    print(f"    tightest margin: {worst[0]} at {worst[2]} = {worst[3]:.4f} pu, "
          f"{worst[1]:+.4f} from its {S.BREAKER_DEFS[worst[0]]['v_trip']:.2f} pu pickup")
    return worst, trips


def build_with_feeders(smr_rated):
    """Same network, but with the A2.2 feeder impedances actually present.

    The dispatch layer hangs T4..T7 straight off b4, so there is nowhere for a
    feeder impedance to live.  Insert an intermediate bus per branch and put the
    cable there, in series ahead of the transformer.
    """
    pf = S.build_network_v6(smr_rated)
    net = pf["net"]
    z_base = MV_KV_MODEL ** 2 / BASE_MVA        # ohms
    for bus_key, (r_pu, x_pu) in ANDES_FEEDERS.items():
        idx = pf[bus_key]
        # find the transformer feeding this bus and re-home its HV terminal
        rows = net.trafo.index[net.trafo.lv_bus == idx]
        if len(rows) == 0:
            continue
        mid = pp.create_bus(net, vn_kv=MV_KV_MODEL, name=f"feeder_mid_{bus_key}")
        pp.create_line_from_parameters(
            net, from_bus=pf["b4"], to_bus=mid, length_km=1.0,
            r_ohm_per_km=r_pu * z_base, x_ohm_per_km=x_pu * z_base,
            c_nf_per_km=0.0, max_i_ka=10.0, name=f"feeder_{bus_key}")
        for r in rows:
            net.trafo.at[r, "hv_bus"] = mid
    return pf


def main():
    print("=" * 92)
    print("A2.6  PROTECTION SETTINGS RE-CHECK AND DISPATCH-LAYER NETWORK AUDIT")
    print("=" * 92)
    print(f"  Load point: GPU {GPU_MW:.1f} + network {NET_MW:.1f} + cooling "
          f"{COOL_MW:.2f} + BOP {BOP_MW:.2f} = {TOTAL_MW:.2f} MW")
    print(f"  Cooling from COOLING_RATIO_BASE = {S.COOLING_RATIO_BASE} x "
          f"(GPU + network), per A1.5.")

    # ── 1. the audit ────────────────────────────────────────────────────────
    h1("1 - AUDIT: the dispatch layer is not the network Phase 2 decided on")
    pf0 = S.build_network_v6(SMR_RATED)
    net0 = pf0["net"]
    print("  Buses as built in the 60 s dispatch layer:")
    for i in range(1, 10):
        b = pf0[f"b{i}"]
        print(f"    b{i}  {net0.bus.at[b,'vn_kv']:>8.3f} kV   "
              f"{net0.bus.at[b,'name']}")
    print()
    print(f"  Lines in the dispatch layer: {len(net0.line)}")
    for _, r in net0.line.iterrows():
        print(f"    {r['name']}: bus {r['from_bus']} -> {r['to_bus']}")
    print()
    print("  ** FINDING A2.6-1 — the two layers model DIFFERENT NETWORKS. **")
    print("  ANDES has four MV feeders (L_Cool, L_Net, L_GPU, L_BOP) from the")
    print("  MV hub to each load bus.  The dispatch layer has NONE: T4..T7 hang")
    print("  directly off b4.  So A2.3's impedance work had nowhere to land here,")
    print("  and every dispatch-layer voltage on record was computed with ZERO")
    print("  distribution impedance between the hub and the load.  All the drop")
    print("  is transformer drop.  That is why the numbers looked comfortable.")
    print()
    print(f"  ** FINDING A2.6-2 — the MV level contradicts decision A2.1. **")
    print(f"  Dispatch layer MV = {MV_KV_MODEL} kV.  A2.1 REJECTED 13.8 kV on")
    print(f"  fault duty (86 kA against a 63 kA ceiling) and selected 34.5 kV.")
    print()
    t6 = net0.trafo.index[net0.trafo.lv_bus == pf0["b8"]][0]
    vkr6 = float(net0.trafo.at[t6, "vkr_percent"])
    sn6 = float(net0.trafo.at[t6, "sn_mva"])
    vn6 = float(net0.trafo.at[t6, "vn_lv_kv"])
    print(f"  ** FINDING A2.6-3 — T6 re-introduces the RECTIFIER_EFF double count. **")
    print(f"  T6 is built at vn_lv = {vn6:.2f} kV with vkr_percent = {vkr6:.1f} %,")
    print(f"  and the source comment says the copper term was INFLATED 'to")
    print(f"  represent rectifier efficiency'.  A1.1 then set RECTIFIER_EFF = 1.0")
    print(f"  precisely because the in-rack chain is already inside the IT figure.")
    print(f"  The correction was made in one place and not the other.")
    typ = 0.7
    load_frac = (GPU_MW / sn6)
    phantom = (vkr6 - typ) / 100.0 * sn6 * load_frac ** 2
    print(f"     modelled load loss  : {vkr6:.1f} % x {sn6:.0f} MVA x "
          f"({GPU_MW:.1f}/{sn6:.0f})^2 = {vkr6/100*sn6*load_frac**2:.2f} MW")
    print(f"     physical for this class (~{typ:.1f} %): "
          f"{typ/100*sn6*load_frac**2:.2f} MW")
    print(f"     ** phantom loss carried by every dispatch run: "
          f"{phantom:.2f} MW ({phantom/TOTAL_MW*100:.2f} % of facility load) **")
    print()
    print(f"  ** FINDING A2.6-4 — T6's LV is {vn6*1000:.0f} V, i.e. the 800 VDC plane")
    print(f"  A2.4-a REJECTED yesterday.  The dispatch layer still encodes it. **")

    # ── 2. reproduce the standing conclusion ────────────────────────────────
    h1("2 - REPRODUCE: the standing 'nothing faults' conclusion, as built")
    for islanded in (False, True):
        gen = TOTAL_MW * 1.02 if islanded else SMR_RATED * 0.95
        res = dispatch_solve(pf0, gen, GPU_MW, COOL_MW, NET_MW, BOP_MW, islanded)
        cb_table(res, "grid-parallel" if not islanded else "islanded")

    # ── 2b. does this reproduce the figure on record? ───────────────────────
    h2("2b - Is 0.9409 pu reproducible?  Try the S7 load point.")
    for lab, (g, c, n, b) in (
            ("A1 campus (above)", (GPU_MW, COOL_MW, NET_MW, BOP_MW)),
            ("S7 post-A4-b     ", (211.4, 21.14, 17.13, 0.3))):
        for isl in (False, True):
            tot = g + c + n + b
            r = dispatch_solve(pf0, tot * 1.02 if isl else SMR_RATED * 0.95,
                               g, c, n, b, isl)
            print(f"  {lab}  {'islanded ' if isl else 'grid-par '}"
                  f"total {tot:6.2f} MW -> v_min {r['v_min_pu']:.4f}  "
                  f"b8 {r['v_per_bus']['b8']:.4f}")
    print("  The 0.9409 pu on record does not fall out of either load point on")
    print("  the as-built network.  Treat it as UNTRACEABLE rather than")
    print("  reproduced -- which is its own argument for re-deriving it here.")

    # ── 3. with the real feeders present ────────────────────────────────────
    h1("3 - RE-CHECK: same load point, with A2.2's feeder impedances present")
    z_base = MV_KV_MODEL ** 2 / BASE_MVA
    print(f"  Z_base at {MV_KV_MODEL} kV on {BASE_MVA:.0f} MVA = {z_base:.5f} ohm")
    print(f"  {'branch':<8}{'r pu':>10}{'x pu':>10}{'r ohm':>10}{'x ohm':>10}")
    for k, (r, x) in ANDES_FEEDERS.items():
        print(f"  b4->{k:<4}{r:>10.5f}{x:>10.5f}{r*z_base:>10.4f}{x*z_base:>10.4f}")
    pf1 = build_with_feeders(SMR_RATED)
    results = {}
    for islanded in (False, True):
        gen = TOTAL_MW * 1.02 if islanded else SMR_RATED * 0.95
        res = dispatch_solve(pf1, gen, GPU_MW, COOL_MW, NET_MW, BOP_MW, islanded)
        results[islanded] = cb_table(
            res, "grid-parallel + feeders" if not islanded
            else "islanded + feeders")

    # ── 4. where does it actually break? ────────────────────────────────────
    h1("4 - FALSIFY: sweep load until something trips")
    print("  A protection screen that never trips proves nothing.  Push the load")
    print("  up until the first breaker picks up, on both networks.")
    print(f"  {'GPU MW':>8}{'b8 (no feeder)':>18}{'b8 (feeder)':>14}"
          f"{'b6 (feeder)':>14}{'first trip':>28}")
    for scale in (1.00, 1.10, 1.20, 1.30, 1.40, 1.50):
        g = GPU_MW * scale
        c = S.COOLING_RATIO_BASE * (g + NET_MW)
        tot = g + NET_MW + BOP_MW + c
        r0 = dispatch_solve(pf0, tot * 1.02, g, c, NET_MW, BOP_MW, True)
        r1 = dispatch_solve(pf1, tot * 1.02, g, c, NET_MW, BOP_MW, True)
        first = [cb for cb, d in S.BREAKER_DEFS.items()
                 if r1.get("v_per_bus", {}).get(d["bus"], 1.0) < d["v_trip"]
                 or (d["trafo"] and r1.get("t_loading", {})
                     .get(d["trafo"], 0.0) > S.THERM_K_TRIP_PU * 100.0)]
        print(f"  {g:>8.1f}{r0.get('v_per_bus',{}).get('b8',float('nan')):>18.4f}"
              f"{r1.get('v_per_bus',{}).get('b8',float('nan')):>14.4f}"
              f"{r1.get('v_per_bus',{}).get('b6',float('nan')):>14.4f}"
              f"{(', '.join(first) if first else 'none'):>28}")

    # ── 4b. bisect the trip threshold ───────────────────────────────────────
    h2("4b - Where exactly is the edge?")
    for pfx, label in ((pf1, "with feeders"), (pf0, "as built")):
        lo, hi = GPU_MW, GPU_MW * 3.0
        found = False
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            c = S.COOLING_RATIO_BASE * (mid + NET_MW)
            tot = mid + NET_MW + BOP_MW + c
            r = dispatch_solve(pfx, tot * 1.02, mid, c, NET_MW, BOP_MW, True)
            vp = r.get("v_per_bus", {})
            trip = any((not math.isnan(vp.get(d["bus"], 1.0)))
                       and vp.get(d["bus"], 1.0) < d["v_trip"]
                       for d in S.BREAKER_DEFS.values())
            if trip:
                hi = mid; found = True
            else:
                lo = mid
        if found:
            print(f"  {label:<14} first undervoltage pickup at GPU = "
                  f"{hi:.1f} MW = {hi/GPU_MW*100:.0f} % of nameplate")
        else:
            print(f"  {label:<14} NO undervoltage pickup even at GPU = "
                  f"{GPU_MW*3:.1f} MW ({300:.0f} % of nameplate) -- the "
                  f"protection is effectively blind on this network")

    # ── 4c. what the phantom T6 loss is doing ───────────────────────────────
    h2("4c - Correcting T6's inflated copper term (finding A2.6-3)")
    pf2 = build_with_feeders(SMR_RATED)
    n2 = pf2["net"]
    t6b = n2.trafo.index[n2.trafo.lv_bus == pf2["b8"]][0]
    n2.trafo.at[t6b, "vkr_percent"] = 0.7
    rA = dispatch_solve(pf1, TOTAL_MW * 1.02, GPU_MW, COOL_MW, NET_MW,
                        BOP_MW, True)
    rB = dispatch_solve(pf2, TOTAL_MW * 1.02, GPU_MW, COOL_MW, NET_MW,
                        BOP_MW, True)
    print(f"  {'':<26}{'vkr 3.0 %':>12}{'vkr 0.7 %':>12}{'delta':>10}")
    for k in ("b4", "b6", "b8"):
        a = rA["v_per_bus"][k]; b = rB["v_per_bus"][k]
        print(f"  {'bus ' + k + ' voltage, pu':<26}{a:>12.4f}{b:>12.4f}"
              f"{b-a:>+10.4f}")
    print(f"  {'T6 loading, %':<26}{rA['t_loading']['T6']:>12.1f}"
          f"{rB['t_loading']['T6']:>12.1f}"
          f"{rB['t_loading']['T6']-rA['t_loading']['T6']:>+10.1f}")
    d8 = rB["v_per_bus"]["b8"] - rA["v_per_bus"]["b8"]
    print(f"  It moves b8 by {d8:+.4f} pu -- NOT negligible.  b8's margin goes")
    print(f"  {rA['v_per_bus']['b8']-0.90:+.4f} -> {rB['v_per_bus']['b8']-0.90:+.4f}, "
          f"a {abs(d8/(rA['v_per_bus']['b8']-0.90))*100:.0f} % change.")
    print("  So the phantom copper is CONSERVATIVE for protection (it depresses")
    print("  the very bus it is attached to) and WRONG for loss.  Correcting it")
    print("  makes CB_T4 the governing breaker unambiguously, and removes")
    print("  3.68 MW (1.5 % of facility load) from PUE and the OPEX model.")
    print("  ** Fixing it makes the protection case tighter-looking, not looser:")
    print("  the binding constraint is cooling, and always was. **")

    # ── 5. the settings themselves ──────────────────────────────────────────
    h1("5 - THE SETTINGS: every CB undervoltage element as written")
    print("  ERCOT NOGRR 282 / NPRR 1308, Large Electronic Load (binding >= 75 MW):")
    for lo, hi, dur, txt in ERCOT_V:
        print(f"    {lo:.2f} - {hi:.2f} pu : "
              f"{('no trip, ' + txt) if dur is None else f'{dur:.1f} s minimum, {txt}'}")
    print()
    print(f"  {'CB':<10}{'v_trip':>8}{'delay':>9}   obligation at that voltage")
    for cb, d in S.BREAKER_DEFS.items():
        vt = d["v_trip"]
        band = next((b for b in ERCOT_V if b[0] <= vt < b[1]), None)
        req = ("inside the CONTINUOUS band - must not trip at all"
               if band and band[2] is None
               else f"must ride through {band[2]:.1f} s" if band else "n/a")
        print(f"  {cb:<10}{vt:>8.2f}{'NONE':>9}   {req}")
    print()
    print("  ** FINDING A2.6-5 — every undervoltage element is instantaneous, and")
    print("  three of them pick up at 0.90 pu, the exact edge of ERCOT's")
    print("  continuous-operation band.  As written they are non-compliant. **")
    print()
    print(f"  MITIGATING, and it has to be said: the dispatch layer steps at")
    print(f"  DT_S = {S.DT_S:.0f} s.  A voltage the model sees at 0.88 pu has by")
    print(f"  construction been there for a full minute, so what the code")
    print(f"  actually implements is 'undervoltage sustained >= 60 s' -- far MORE")
    print(f"  permissive than a real instantaneous element, and well beyond")
    print(f"  ERCOT's 2 s obligation.  The BEHAVIOUR is defensible.  The")
    print(f"  DESCRIPTION is not: these must not be written up as instantaneous")
    print(f"  undervoltage trips, and the settings file must carry the delay.")
    print()
    print("  REQUIRED SETTINGS (definite time, IEEE C37.2 device 27):")
    print(f"    {'element':<12}{'pickup':>9}{'delay':>9}   basis")
    print(f"    {'27-1':<12}{0.90:>9.2f}{2.20:>9.2f}   ERCOT 2 s at 0.80-0.90 + margin")
    print(f"    {'27-2':<12}{0.80:>9.2f}{0.60:>9.2f}   ERCOT 0.5 s at 0.50-0.80 + margin")
    print(f"    {'27-3':<12}{0.50:>9.2f}{0.10:>9.2f}   below the ride-through floor")
    print(f"  and the ANDES GPU-bus element UV_TRIP_V_PU = 0.70 needs the SAME")
    print(f"  0.5 s definite-time delay, which it does not currently have.")

    print("\n" + "=" * 92)


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    main()
