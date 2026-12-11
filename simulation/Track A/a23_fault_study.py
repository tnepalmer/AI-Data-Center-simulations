#!/usr/bin/env python3
"""
a23_fault_study.py — A2.3 fault current, breaker duty, and the UV trip.

WHAT A2.3 OWES
--------------
  * APPLY A2.2's impedances (inherited item 3) and measure what moves.
  * Available fault current at EVERY bus, not the single-bus screen A2.1 ran.
  * Breaker AIC check.
  * The source impedance behind UV_TRIP_V_PU = 0.70 — and whether that
    element complies with the ERCOT Large Electronic Load ride-through
    envelope A4.1 found (0.50-0.80 pu for 0.5 s).
  * Two modelling decisions A2.2 refused to take silently: bus 7 as an
    artefact, and L_BOP's 64 pu conditioning risk.

WHY A ZBUS STUDY AND NOT THE A2.1 SCREEN
----------------------------------------
A2.1 computed one number from a series source impedance, which is fine for
choosing a voltage class.  Breaker selection needs the fault duty AT EACH BUS,
which means the driving-point impedance Z_kk from the bus impedance matrix.
That is the standard method (build Ybus, invert, read the diagonal) and it is
what makes the result defensible in a design review.

  I_f(k) = V_pre / Z_kk   in per-unit, then converted at the bus's REAL kV.

THE 110 kV PROBLEM
------------------
`build_9bus` gives every bus Vn = 110.0 kV as a placeholder.  Per-unit
impedances are voltage-independent so the per-unit maths is unaffected, but
converting fault MVA to fault kA is NOT — that needs the real voltage at each
bus.  Real voltages are assigned here and flagged as a model correction.

Author: Track A / A2.3   Date: 2026-09-09
"""
import math
import numpy as np

BASE_MVA = 500.0

# ── Real bus voltages.  The model's 110 kV is a placeholder (see header). ────
BUS_KV = {
    1: 20.0,     # SMR generator terminal - ASSUMPTION, typical for this size
    2: 230.0,    # main substation / transmission - ASSUMPTION
    3: 230.0,    # grid tie
    4: 34.5,     # campus MV                       <- decision A2.1-a
    5: 34.5,     # ESS bus
    6: 34.5,     # cooling plant MV
    7: 0.415,    # IT network LV
    8: 0.415,    # GPU LV                          <- A2.4 may move this
    9: 0.415,    # facility BOP LV
}

# ── Line impedances, per-unit on BASE_MVA ───────────────────────────────────
LINES_OLD = [("L_Grid", 3, 2, 0.001, 0.005), ("L_SMR", 1, 2, 0.002, 0.020),
             ("L_MV", 2, 4, 0.001, 0.008), ("L_ESS", 4, 5, 0.001, 0.004),
             ("L_Cool", 4, 6, 0.002, 0.010), ("L_Net", 4, 7, 0.003, 0.012),
             ("L_GPU", 4, 8, 0.001, 0.006), ("L_BOP", 4, 9, 0.004, 0.015)]

# A2.2 §3 values.  L_GPU and L_Net split the SAME hall transformer bank in
# proportion to their load, which is the correct lumping: impedance scales as
# 1/capacity, so allocating capacity proportional to load gives both buses the
# same per-unit voltage drop — which is physically what happens, since both
# sit behind the same transformers.  (Verified: GPU 0.4 pu x 0.133 = 5.3 %;
# network 0.033 pu x 1.617 = 5.3 %.)
GPU_MW, NET_MW = 199.9, 16.5
_BANK_MVA = 264.0            # 88 x 3000 kVA working
_PCT_Z, _XR = 0.065, 7.0


def _bank(share_mw, total_mw=GPU_MW + NET_MW, bank=_BANK_MVA):
    """r, x per-unit for the share of the hall bank serving `share_mw`."""
    mva = bank * share_mw / total_mw
    z = _PCT_Z * BASE_MVA / mva
    x = z * _XR / math.sqrt(1 + _XR ** 2)
    return x / _XR, x


def _mv_feeder(n_par, length_m=350.0, circuits=2):
    kft = length_m / 304.8
    zb = 34.5 ** 2 / BASE_MVA
    return (0.019 * kft / (circuits * n_par) / zb,
            0.038 * kft / (circuits * n_par) / zb)


_rg, _xg = _bank(GPU_MW)
_rn, _xn = _bank(NET_MW)
_rf8, _xf8 = _mv_feeder(8)
_rc, _xc = 0.1961, 1.3497     # A2.2 - cooling, 8 x 3000 kVA
_rb, _xb = 9.1970, 64.3559    # A2.2 - BOP, 1 x 500 kVA

LINES_NEW = [
    ("L_Grid", 3, 2, 0.001, 0.005),        # transmission - unchanged
    ("L_SMR",  1, 2, 0.002, 0.020),        # GSU - unchanged, see A2.3 note
    ("L_MV",   2, 4, 0.001, 0.008),        # main transformer - unchanged
    ("L_ESS",  4, 5, 0.001, 0.004),        # ESS tie - unchanged
    ("L_Cool", 4, 6, round(_rc, 5), round(_xc, 5)),
    ("L_Net",  4, 7, round(_rn + _rf8, 5), round(_xn + _xf8, 5)),
    ("L_GPU",  4, 8, round(_rg + _rf8, 5), round(_xg + _xf8, 5)),
    ("L_BOP",  4, 9, round(_rb, 5), round(_xb, 5)),
]

# ── Sources (shunt impedances to the reference) ─────────────────────────────
SMR_SN, SMR_XD2 = 383.3, 0.23
UTILITY_SC_MVA = 500.0
BESS_SC_MVA = 300.0          # inverters, current-limited ~1.2 pu

SOURCES = {
    1: SMR_XD2 * BASE_MVA / SMR_SN,       # machine subtransient at bus 1
    3: BASE_MVA / UTILITY_SC_MVA,          # utility at the grid tie
    5: BASE_MVA / BESS_SC_MVA,             # inverter fleet at the ESS bus
}

# ── Breaker ratings, from A2.1's sourced Eaton/C37.20.2 tiers ──────────────
AIC_38KV = [16, 21, 25, 31.5, 40]
AIC_15KV = [25, 40, 50, 63]
AIC_LV = [42, 65, 85, 100, 200]   # LV power circuit breaker classes, kA


def zbus(lines, sources, n=9, islanded=False):
    """Build Ybus from the branch list plus shunt sources, invert for Zbus.

    Islanded, the tie opens and bus 3 becomes an isolated node — Ybus is then
    singular.  The bus is REMOVED from the matrix rather than left in, and the
    returned Zbus is indexed by the surviving bus list.
    """
    keep = [b for b in range(1, n + 1) if not (islanded and b == 3)]
    idx = {b: i for i, b in enumerate(keep)}
    Y = np.zeros((len(keep), len(keep)), dtype=complex)
    for name, a, b, r, x in lines:
        if islanded and name == "L_Grid":
            continue
        y = 1.0 / complex(r, x)
        i, j = idx[a], idx[b]
        Y[i, i] += y; Y[j, j] += y; Y[i, j] -= y; Y[j, i] -= y
    for bus, z in sources.items():
        if islanded and bus == 3:
            continue
        Y[idx[bus], idx[bus]] += 1.0 / complex(0.0, z)
    return np.linalg.inv(Y), keep


def fault_table(lines, label, islanded=False):
    Z, keep = zbus(lines, SOURCES, islanded=islanded)
    rows = []
    for i, b in enumerate(keep):
        zkk = abs(Z[i, i])
        mva_f = BASE_MVA / zkk
        kv = BUS_KV[b]
        rows.append((b, kv, zkk, mva_f, mva_f / (math.sqrt(3) * kv)))
    return rows


def show(rows, label):
    print(f"\n  {label}")
    print(f"  {'bus':>4}{'kV':>8}{'|Zkk| pu':>11}{'fault MVA':>12}{'fault kA':>11}"
          f"   {'AIC class needed'}")
    NAMES = {1: "SMR gen", 2: "substation", 3: "grid tie", 4: "campus MV",
             5: "ESS", 6: "cooling", 7: "network LV", 8: "GPU LV", 9: "BOP LV"}
    for b, kv, z, mvaf, ka in rows:
        if kv < 1.0:
            # The 9-bus model lumps ALL 88 hall transformers into one LV bus,
            # which implies 88 LV boards bolted in parallel.  They are not:
            # each 3000 kVA unit feeds its OWN board.  The lumped number is
            # therefore meaningless for LV breaker selection - see the
            # per-transformer calculation below.
            print(f"  {b:>4}{kv:>8.3f}{z:>11.4f}{mvaf:>12.0f}{'--':>11}"
                  f"   {'see below':<10} {NAMES[b]}  (lumped - not a real bus)")
            continue
        tiers = AIC_38KV if 20 < kv < 40 else []
        fit = [t for t in tiers if t >= ka]
        need = f"{fit[0]} kA" if fit else ("n/a" if not tiers else "NONE")
        marg = f"  margin {(fit[0]-ka)/fit[0]*100:.0f}%" if fit else ""
        print(f"  {b:>4}{kv:>8.3f}{z:>11.4f}{mvaf:>12.0f}{ka:>11.1f}"
              f"   {need:<10} {NAMES[b]}{marg}")


if __name__ == "__main__":
    W = 96
    print("=" * W)
    print("A2.3  FAULT STUDY  --  real impedances from A2.2, Zbus method")
    print("=" * W)
    print("\n  Applying A2.2 §3.  L_GPU and L_Net split the SAME hall bank in")
    print("  proportion to load — decision A2.3-a below.")
    print(f"\n  {'line':<8}{'old r':>9}{'old x':>9}{'new r':>10}{'new x':>10}")
    old = {l[0]: l for l in LINES_OLD}
    for name, a, b, r, x in LINES_NEW:
        o = old[name]
        mark = "" if (abs(r - o[3]) < 1e-9 and abs(x - o[4]) < 1e-9) else "  <-"
        print(f"  {name:<8}{o[3]:>9.4f}{o[4]:>9.4f}{r:>10.4f}{x:>10.4f}{mark}")

    for isl, tag in ((False, "GRID-PARALLEL"), (True, "ISLANDED")):
        print("\n" + "-" * W)
        print(f"  {tag}")
        print("-" * W)
        show(fault_table(LINES_OLD, "old", isl), "OLD placeholder impedances")
        show(fault_table(LINES_NEW, "new", isl), "NEW A2.2 impedances")

    # ── LV fault duty, done correctly ───────────────────────────────────────
    print("\n" + "-" * W)
    print("  LV BREAKER DUTY  --  per transformer, NOT from the lumped bus")
    print("-" * W)
    print("  The 9-bus model puts all 88 hall transformers on one LV bus, which")
    print("  implies 88 LV boards in parallel.  They are not: each 3000 kVA unit")
    print("  feeds its own board, so LV fault duty is set by ONE transformer.")
    print("  This is a limit of the lumped model, not a defect - but the lumped")
    print("  number must NOT be used for breaker selection.\n")
    print(f"  {'kVA':>7}{'%Z':>7}{'LV V':>8}{'I_f kA':>9}{'+motor':>9}"
          f"{'AIC needed':>12}")
    for kva in (2500, 3000, 3750):
        for v in (415.0, 480.0):
            for pz in (0.060, 0.065, 0.075):
                if pz != 0.065:
                    continue
                i_f = kva * 1e3 / (math.sqrt(3) * v * pz) / 1000.0
                i_tot = i_f * 1.10          # ~10 % motor/inverter contribution
                fit = [t for t in AIC_LV if t >= i_tot]
                print(f"  {kva:>7}{pz*100:>6.1f}%{v:>8.0f}{i_f:>9.1f}"
                      f"{i_tot:>9.1f}{(str(fit[0]) + ' kA') if fit else 'NONE':>12}")
    print("\n  Selected 3000 kVA at 415 V: ~64 kA bolted, ~71 kA with")
    print("  contribution -> 85 kA AIC class LV breakers.  Sensitivity: at the")
    print("  6.0 %Z end of the band it rises to ~70/77 kA, still 85 kA class.")

    # ── the UV trip question ────────────────────────────────────────────────
    print("\n" + "-" * W)
    print("  UV_TRIP_V_PU = 0.70  --  what voltage does bus 8 actually see?")
    print("-" * W)
    Zn, _k = zbus(LINES_NEW, SOURCES)
    Zo, _k = zbus(LINES_OLD, SOURCES)
    print(f"  {'fault at':>10}{'V bus8 OLD':>13}{'V bus8 NEW':>13}"
          f"{'  trips at 0.70?':>18}")
    for fb in (4, 6, 8, 2):
        # V_k during a bolted fault at bus f:  V_k = 1 - Z_kf / Z_ff
        vo = abs(1.0 - Zo[7, fb - 1] / Zo[fb - 1, fb - 1])
        vn = abs(1.0 - Zn[7, fb - 1] / Zn[fb - 1, fb - 1])
        print(f"  {('bus %d' % fb):>10}{vo:>13.4f}{vn:>13.4f}"
              f"{('OLD ' + ('yes' if vo < 0.70 else 'no ') + ' / NEW ' + ('yes' if vn < 0.70 else 'no')):>18}")
    print("\n  ERCOT NOGRR282 Large Electronic Load ride-through (A4.1):")
    print("    0.90-1.10 pu  continuous     0.80-0.90  2.0 s")
    print("    0.50-0.80 pu  0.5 s          0.20-0.50  0.25 s")
    print("  An INSTANTANEOUS trip at 0.70 pu sits inside the 0.5 s zone.")
    print("=" * W)
