#!/usr/bin/env python3
"""
a8_harmonics.py -- A8 / A8-a / A8-b (7 Oct 2026): harmonic study of the campus.

    python "Track A/a8_harmonics.py"   ->  Track A/a8_results.json, Track A/a8_scan.png

Plain Python on data the project already has (A2.2 unit substation, A2.3 Zbus fault
study, A8 scoping).  No new tool in the stack.  Answers four questions:

  1. IEEE 519-2022 current (TDD, individual) and voltage (THD) at the internal
     480 V bus, the campus MV bus 4, and the true PCC (the utility tie), across the
     iTHD band 6 % (typical) .. 14.2 % (bound implied by the published PF > 0.99),
     for coherent summation (alpha = 1, worst case) and IEC 61000-3-6 indicative
     summation exponents.
  2. A8-a: driving-point impedance scan of the 480 V plane (unit-sub leakage
     against rack EMI/DC-link capacitance), resonance frequency, Q and the
     amplification of each characteristic harmonic, at full and low load.
  3. A8-b: the emergency-checkpoint state -- shelves at ~16 % load, the
     grid-forming inverter as the only source -- versus normal operation.
  4. C57.110 harmonic loss factor F_HL and K-factor for the 3000 kVA units (and T6).

Every input is tagged: SRC sourced / DER derived / ASM assumption.
"""
import json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- inputs
F1 = 60.0
V_LV = 480.0                       # SRC A2.4-a, 3-wire delta-fed 480 V plane
S_UNIT = 3.0e6                     # SRC A2.2: 3000 kVA unit substation
ZPCT, XR = 0.065, 7.0              # ASM A2.2 T2/T3: 6.5 %Z (6.0-7.5), X/R 7 (6-8)
P_UNIT = 16 * 142e3                # DER A1.2: 16 racks x 142 kW per unit sub = 2.272 MW
SHELVES = 128                      # DER 16 racks x 8 shelves
I_LV_FL = 3283.0                   # DER A8 scoping: 480 V I1 at 91 % (16 racks)
ISC_LV = 55.5e3                    # SRC A2.3: 480 V secondary fault current
C_SHELF_LL_UF = (2.0, 10.0)        # ASM A8 scoping: 2-10 uF equivalent per shelf
# MV bus 4 and source split (A2.3 Zbus, 500 MVA base)
SBASE = 500e6
V_MV = 34.5e3
Z44_GP, ISC_MV_GP = 0.2180, 38.4e3  # SRC A2.3 grid-parallel
ISC_MV_IS = 30.5e3                  # SRC A2.3 islanded
I_MV_FL = 3652.0                    # SRC A8 scoping: campus I1 at 34.5 kV
Z_UTIL = 1.0                        # ASM A2.1 C-series: utility 500 MVA at the PCC -> 1.0 pu
Z_SMR = 0.23 * SBASE / 383.3e6 + 0.08 * SBASE / 400e6   # SRC/ASM A2.1: x''d 0.23 on 383.3 MVA + GSU 8 % on 400 MVA
# the inverter path is what Zbus implies after the utility and SMR paths (DER)
Z_INV = 1.0 / (1.0 / Z44_GP - 1.0 / Z_UTIL - 1.0 / Z_SMR)
XR_SRC = 10.0                       # ASM transmission-source X/R for damping
P_CAMPUS = 249.97e6                 # SRC A1.2
P_CHECKPOINT_IT = 58.7e6            # SRC A1.5 checkpoint IT floor
IT_FULL = 199.9e6                   # SRC A1.2
GFM_MW = 275e6                      # SRC D-1 (8 halls)
X_GFM_PU_OWN = (0.10, 0.20)         # ASM grid-forming output filter / virtual reactance, own base

# Residual spectrum shape of a three-phase active-PFC front end, relative to h5 (ASM:
# characteristic 6k+-1 orders, roughly 1/h decay; no triplens on a 3-wire delta plane,
# no evens).  Scaled so its RSS equals the iTHD under study.
SHAPE = {5: 1.00, 7: 0.75, 11: 0.55, 13: 0.42, 17: 0.25, 19: 0.20, 23: 0.12,
         25: 0.10, 29: 0.06, 31: 0.05, 35: 0.04, 37: 0.03, 41: 0.02, 43: 0.02, 47: 0.015, 49: 0.015}
ITHD_TYP, ITHD_BOUND = 0.06, 0.142  # ASM typical 5-8 %; DER PF>0.99 -> <=14.2 %
LOWLOAD_ITHD_MULT = (2.0, 4.0)      # ASM A8 scoping: iTHD 2-4x at ~16 % load


def spectrum(ithd):
    k = ithd / math.sqrt(sum(v * v for v in SHAPE.values()))
    return {h: k * v for h, v in SHAPE.items()}          # per unit of the unit's I1


def alpha(h, mode):
    if mode == "coherent":
        return 1.0
    return 1.0 if h < 5 else (1.4 if h <= 10 else 2.0)  # IEC/TR 61000-3-6 indicative


def aggregate(spec_unit, n, mode):
    """Harmonic current of n identical sources, per unit of their total I1."""
    return {h: v * n ** (1.0 / alpha(h, mode)) / n for h, v in spec_unit.items()}


PHASE_SHIFT_RESIDUAL = 0.15         # ASM residual of the cancelled orders with half the unit subs
                                    # Dyn1 and half Dyn11 (imbalance between the two halves)


def phase_shift(spec, on):
    """Half the unit substations Dyn1, half Dyn11: the two 480 V groups are 30 deg apart,
    so seen from the MV bus the 6k+-1 orders with k odd (5, 7, 17, 19, 29, 31, ...)
    cancel -- quasi-12-pulse.  Applies at bus 4 and upstream only."""
    if not on:
        return spec
    return {h: (c * PHASE_SHIFT_RESIDUAL if (h % 12) in (5, 7) else c) for h, c in spec.items()}


def thd(d):
    return math.sqrt(sum(v * v for v in d.values()))


# IEEE 519-2022 limits.  Table 2 (120 V-69 kV) SRC (comsys/powerquality.blog, MIRUS WP003);
# Table 3 (69-161 kV) = Table 2 halved, Table 4 (>161 kV) per the standard -- values
# entered as recalled from IEEE 519-2014/2022.  VERIFIED 7 Oct 2026 against published reproductions:
# Table 2 + voltage table (2022, powerquality.blog), Tables 3-4 (2014, elspec-ltd.com) -- all values match.
T2 = [(20, (4.0, 2.0, 1.5, 0.6, 0.3, 5.0)), (50, (7.0, 3.5, 2.5, 1.0, 0.5, 8.0)),
      (100, (10.0, 4.5, 4.0, 1.5, 0.7, 12.0)), (1000, (12.0, 5.5, 5.0, 2.0, 1.0, 15.0)),
      (1e9, (15.0, 7.0, 6.0, 2.5, 1.4, 20.0))]
T3 = [(lim, tuple(x / 2 for x in v)) for lim, v in T2]
T4 = [(25, (1.0, 0.5, 0.38, 0.15, 0.1, 1.5)), (50, (2.0, 1.0, 0.75, 0.3, 0.15, 2.5)),
      (1e9, (3.0, 1.5, 1.15, 0.45, 0.22, 3.75))]
VLIM = [(1e3, (5.0, 8.0)), (69e3, (3.0, 5.0)), (161e3, (1.5, 2.5)), (1e12, (1.0, 1.5))]


def ilimits(v, ratio):
    tab = T2 if v <= 69e3 else (T3 if v <= 161e3 else T4)
    for lim, vals in tab:
        if ratio < lim:
            return vals
    return tab[-1][1]


def band(h):
    return 0 if h < 11 else 1 if h < 17 else 2 if h < 23 else 3 if h < 35 else 4


def vlimits(v):
    for lim, vals in VLIM:
        if v <= lim:
            return vals


def check(name, v, ratio, cur_pu_IL, v_pu):
    """cur_pu_IL: harmonic currents per unit of I_L; v_pu: harmonic voltages per unit."""
    L = ilimits(v, ratio)
    worst = max(((100 * c) / L[band(h)], h) for h, c in cur_pu_IL.items())
    vl = vlimits(v)
    worst_v = max(100 * x for x in v_pu.values())
    return dict(bus=name, kV=v / 1e3, isc_il=round(ratio, 1), tdd_pct=round(100 * thd(cur_pu_IL), 2),
                tdd_limit=L[5], worst_individual_ratio=round(worst[0], 2), worst_h=worst[1],
                vthd_pct=round(100 * thd(v_pu), 2), vthd_limit=vl[1],
                v_indiv_max_pct=round(worst_v, 2), v_indiv_limit=vl[0],
                current_pass=(100 * thd(cur_pu_IL) <= L[5] and worst[0] <= 1.0),
                voltage_pass=(100 * thd(v_pu) <= vl[1] and worst_v <= vl[0]))


# ---------------------------------------------------------------- 1. compliance
def lv_case(ithd, mode, lowload=1.0):
    """One unit substation's 480 V secondary."""
    spec = aggregate(spectrum(ithd), SHELVES, mode)
    i = {h: c * lowload for h, c in spec.items()}               # per unit of the bus I_L
    zb = V_LV ** 2 / S_UNIT
    x1 = ZPCT * math.sin(math.atan(XR))                          # pu on unit base
    # V_h = I_h * h * X ; currents are on I_L ~ 0.91 of rating, convert
    il_over_irated = I_LV_FL / (S_UNIT / (math.sqrt(3) * V_LV))
    v = {h: c * il_over_irated * h * x1 for h, c in i.items()}
    return check("480 V unit-sub secondary", V_LV, ISC_LV / I_LV_FL, i, v)


def mv_case(ithd, mode, islanded=False, shift=False):
    n = SHELVES * 88                                            # 88 working unit subs on bus 4
    spec = phase_shift(aggregate(spectrum(ithd), n, mode), shift)
    z = Z44_GP if not islanded else SBASE / (math.sqrt(3) * V_MV * ISC_MV_IS)
    il_pu = I_MV_FL / (SBASE / (math.sqrt(3) * V_MV))           # campus I_L on the 500 MVA base
    v = {h: c * il_pu * h * z for h, c in spec.items()}
    isc = ISC_MV_IS if islanded else ISC_MV_GP
    return check("Campus MV bus 4" + (" (islanded)" if islanded else " (grid-parallel)") + (" +12p" if shift else ""),
                 V_MV, isc / I_MV_FL, spec, v)


def pcc_case(ithd, mode, v_pcc, reactor_online=True, inverter_sink=True, shift=False, util_mva=500.0):
    """The utility tie.  The campus injects at bus 4; the share reaching the utility is
    the current divider at each harmonic (all paths ~inductive, so the divider is
    ~frequency independent).  I_L at the PCC = the maximum import, i.e. the whole
    campus while the reactor is out (D-5: import-only tie)."""
    n = SHELVES * 88
    spec = phase_shift(aggregate(spectrum(ithd), n, mode), shift)
    zu = SBASE / (util_mva * 1e6)
    y = 1 / zu + (1 / Z_SMR if reactor_online else 0) + (1 / Z_INV if inverter_sink else 0)
    share = (1 / zu) / y
    i_campus_pu = I_MV_FL / (SBASE / (math.sqrt(3) * V_MV))      # campus I1 on 500 MVA base
    il_pcc = P_CAMPUS / 0.98 / SBASE                              # max import, pu of base
    cur = {h: c * i_campus_pu * share / il_pcc for h, c in spec.items()}
    # voltage at the PCC: harmonic current into the utility's own impedance
    v = {h: c * il_pcc * h * zu for h, c in cur.items()}
    isc_il = (1 / zu) / il_pcc
    r = check(f"PCC {v_pcc/1e3:.0f} kV {util_mva:.0f} MVA" + ("" if reactor_online else ", reactor out") +
              ("" if inverter_sink else ", inv no sink") + (" +12p" if shift else ""), v_pcc, isc_il, cur, v)
    r["utility_share"] = round(share, 3)
    return r


def compliance():
    out = []
    for ithd in (ITHD_TYP, ITHD_BOUND):
        for mode in ("coherent", "iec"):
            tag = dict(ithd=ithd, summation=mode)
            out.append({**tag, **lv_case(ithd, mode)})
            out.append({**tag, **mv_case(ithd, mode)})
            out.append({**tag, **mv_case(ithd, mode, islanded=True)})
            for sh in (False, True):
                out.append({**tag, **mv_case(ithd, mode, shift=sh)}) if sh else None
                for vp in (138e3, 230e3):
                    for um in (500.0, 2000.0, 5000.0):
                        for ro in (True, False):
                            for sink in (True, False):
                                out.append({**tag, **pcc_case(ithd, mode, vp, ro, sink, sh, um)})
    return out


# ---------------------------------------------------------------- 2. A8-a resonance scan
def scan(c_uf, load_frac, f):
    """Driving-point impedance of the 480 V bus seen by the rack harmonic currents:
    unit-sub leakage (R + jX, X/R 7) // shelf capacitance // emulated-resistor load."""
    zb = V_LV ** 2 / S_UNIT
    zt = ZPCT * zb
    xt = zt * math.sin(math.atan(XR)); rt = zt * math.cos(math.atan(XR))
    L = xt / (2 * math.pi * F1)
    C = c_uf * 1e-6 * SHELVES
    w = 2 * math.pi * f
    zsrc = rt * np.sqrt(f / F1) + 1j * w * L                     # skin-effect-ish R growth (ASM)
    zc = 1 / (1j * w * C)
    if load_frac is None:                                        # undamped: load above its control bandwidth
        zl = np.inf
        y = 1 / zsrc + 1 / zc
    else:
        rl = V_LV ** 2 / (P_UNIT * load_frac)
        y = 1 / zsrc + 1 / zc + 1 / rl
    return 1 / y, L, C, abs(zsrc)


def resonance():
    f = np.linspace(60, 6000, 6000)
    res = []
    for c in C_SHELF_LL_UF:
        for lf, lab in ((1.0, "full load"), (0.16 / 0.54, "checkpoint (~16 % shelf load)"), (None, "no load damping")):
            z, L, C, _ = scan(c, lf, f)
            mag = np.abs(z)
            # amplification relative to the bare transformer reactance at the same f
            zs = np.abs(2 * math.pi * f * L)
            k = int(np.argmax(mag))
            amp = mag / zs
            hamps = {h: round(float(np.interp(h * F1, f, amp)), 2) for h in (11, 13, 17, 19, 23, 25, 29, 31, 35, 37)}
            res.append(dict(c_shelf_uF=c, case=lab, f_res_hz=round(float(f[k]), 0),
                            h_res=round(float(f[k] / F1), 1), z_peak_mohm=round(1e3 * float(mag[k]), 2),
                            amp_at_peak=round(float(amp[k]), 2), amp_by_h=hamps,
                            f0_lc_hz=round(1 / (2 * math.pi * math.sqrt(L * C)), 0)))
    return res


def resonant_vthd(c_uf, load_frac, ithd, mode="coherent"):
    """V_THD at the 480 V bus using the scanned impedance instead of h*X."""
    f = np.array([h * F1 for h in SHAPE])
    z, *_ = scan(c_uf, load_frac, f)
    spec = aggregate(spectrum(ithd), SHELVES, mode)
    i_l = I_LV_FL * (load_frac if load_frac else 0.3)
    vbase = V_LV / math.sqrt(3)
    v = {h: spec[h] * i_l * abs(z[j]) / vbase for j, h in enumerate(SHAPE)}
    return round(100 * thd(v), 2), {h: round(100 * x, 2) for h, x in v.items() if 100 * x > 0.5}


# ---------------------------------------------------------------- 3. A8-b checkpoint
def checkpoint():
    """Ride-through: IT 199.9 -> 58.7 MW, shelves ~54 % -> ~16 %, the grid-forming
    inverter the only source at bus 4 (BWRX-300 case; worst)."""
    out = []
    lf = P_CHECKPOINT_IT / IT_FULL
    for mult in LOWLOAD_ITHD_MULT:
        for xg in X_GFM_PU_OWN:
            z_gfm = xg * SBASE / GFM_MW
            for ithd in (ITHD_TYP, ITHD_BOUND):
                spec = aggregate(spectrum(min(ithd * mult, 0.6)), SHELVES * 88, "coherent")
                il_pu = I_MV_FL * lf / (SBASE / (math.sqrt(3) * V_MV))
                v = {h: c * il_pu * h * z_gfm for h, c in spec.items()}
                v12 = {h: c * il_pu * h * z_gfm for h, c in phase_shift(spec, True).items()}
                out.append(dict(ithd_full_load=ithd, lowload_mult=mult, x_gfm_own_pu=xg,
                                z_gfm_pu500=round(z_gfm, 3),
                                mv_vthd_pct=round(100 * thd(v), 2), mv_vthd_pct_12p=round(100 * thd(v12), 2),
                                harmonic_amps_vs_normal=round(lf * mult, 2)))
    # normal operation reference at bus 4
    spec = aggregate(spectrum(ITHD_TYP), SHELVES * 88, "coherent")
    il_pu = I_MV_FL / (SBASE / (math.sqrt(3) * V_MV))
    vn = 100 * thd({h: c * il_pu * h * Z44_GP for h, c in spec.items()})
    return dict(cases=out, normal_mv_vthd_pct_typ=round(vn, 2), load_fraction=round(lf, 3))


# ---------------------------------------------------------------- 4. C57.110
def c57110(ithd):
    i = spectrum(ithd); i[1] = 1.0
    s2 = sum(v * v for v in i.values())
    fhl = sum(v * v * h * h for h, v in i.items()) / s2
    k = sum(v * v * h * h for h, v in i.items()) / s2
    return dict(ithd=ithd, F_HL=round(fhl, 3), K=round(k, 2))


def plot(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    f = np.linspace(60, 4000, 4000)
    fig, ax = plt.subplots(figsize=(8, 4.2))
    cols = {"full load": "#1f6feb", "checkpoint (~16 % shelf load)": "#d29922", "no load damping": "#cf222e"}
    for c, ls in zip(C_SHELF_LL_UF, ("-", "--")):
        for lf, lab in ((1.0, "full load"), (0.16 / 0.54, "checkpoint (~16 % shelf load)"), (None, "no load damping")):
            z, *_ = scan(c, lf, f)
            ax.plot(f / F1, 1e3 * np.abs(z), ls, color=cols[lab], lw=1.6,
                    label=f"{lab}, {c:.0f} uF/shelf")
    for h in (5, 7, 11, 13, 17, 19, 23, 25, 29, 31, 35, 37):
        ax.axvline(h, color="#999", lw=0.5, alpha=0.5)
    ax.set_xlabel("harmonic order (60 Hz)"); ax.set_ylabel("|Z| at 480 V bus, mOhm")
    ax.set_title("A8-a: driving-point impedance of one 3000 kVA unit-sub 480 V bus")
    ax.set_yscale("log"); ax.legend(fontsize=7, ncol=2); ax.set_xlim(1, 66); ax.grid(alpha=0.25, which="both")
    fig.tight_layout(); fig.savefig(path, dpi=140)


def main():
    res = dict(inputs=dict(Z_UTIL=Z_UTIL, Z_SMR=round(Z_SMR, 4), Z_INV_implied=round(Z_INV, 4),
                           Z44_GP=Z44_GP, ithd_band=[ITHD_TYP, ITHD_BOUND]),
               compliance=compliance(), resonance=resonance(),
               resonant_lv_vthd={f"{c}uF_{lab}_ithd{it}": resonant_vthd(c, lf, it)
                                 for c in C_SHELF_LL_UF
                                 for lf, lab, it in ((1.0, "full", ITHD_TYP), (0.16 / 0.54, "checkpoint", ITHD_TYP * 3),
                                                     (None, "checkpoint-undamped", ITHD_TYP * 3))},
               checkpoint=checkpoint(), c57110=[c57110(ITHD_TYP), c57110(ITHD_BOUND)])
    json.dump(res, open(os.path.join(HERE, "a8_results.json"), "w"), indent=1)
    plot(os.path.join(HERE, "a8_scan.png"))
    return res


if __name__ == "__main__":
    r = main()
    for c in r["compliance"]:
        print(f"{c['ithd']:.3f} {c['summation']:8s} {c['bus'][:42]:42s} TDD {c['tdd_pct']:5.2f}/{c['tdd_limit']:<4} "
              f"ind x{c['worst_individual_ratio']:.2f}@h{c['worst_h']} VTHD {c['vthd_pct']:5.2f}/{c['vthd_limit']} "
              f"{'I-ok' if c['current_pass'] else 'I-FAIL'} {'V-ok' if c['voltage_pass'] else 'V-FAIL'} "
              f"{'share '+str(c.get('utility_share')) if 'utility_share' in c else ''}")
    for x in r["resonance"]: print(x)
    print(r["resonant_lv_vthd"]); print(r["checkpoint"]); print(r["c57110"]); print(r["inputs"])
