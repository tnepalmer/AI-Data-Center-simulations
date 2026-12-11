#!/usr/bin/env python3
"""a23d_worst_case.py -- A2.3-d follow-up (13 Oct 2026). Nathan: "what's the most
conservative one? as in worst case scenario."

For switchgear interrupting duty the worst case is the STRONGEST source, so this
bounds the 34.5 kV bus-4 fault current with every input at its high-current end:
  * utility: (a) 15.06 GVA = 63 kA at 138 kV, the top standard rating of the
    utility's own 138 kV breakers (a 138 kV bus stronger than that would overduty
    the utility's own gear); (b) infinite bus (only L_Grid 0.005 pu remains);
  * transformer impedance at -7.5 % (IEEE C57.12.00 tolerance on nameplate %Z),
    main transformers AND the GSU;
  * inverter fleet: 300 MW (largest G2/G5 minimum) at 1.2 pu as carried, and at
    1.5 pu as a conservative first-cycle bound;
  * machine X''d 0.23 on 383.3 MVA as carried (A2.3).
Network reduction is a23d_bus4_aic.bus4 unchanged (copied, so importing does not
rewrite a23d_bus4_aic.json). Symmetrical kA, then an X/R check: IEEE C37.010
ratings assume X/R = 17; at X/R = 40 (assumed: large transformers + generator) the
asymmetrical current at 2-cycle contact parting is higher, expressed here as the
symmetrical rating a standard (X/R 17) breaker must have.
Writes Track A/a23d_worst_case.json."""
import json, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
B, KV = 500.0, 34.5
XD2, SN_M = 0.23, 383.3
X_GRID, X_ESS = 0.005, 0.004
def ika(z): return B / (math.sqrt(3) * KV * z)
def par(*zs):
    zs = [z for z in zs if z is not None and z < 1e8]
    return 1.0 / sum(1.0 / z for z in zs)
def bus4(util_mva, x_gsu, x_main, inv_mva, n_main=1, split=False):
    z_util = (B / util_mva if util_mva != float('inf') else 0.0) + X_GRID if util_mva > 0 else 1e9
    z_mach = XD2 * B / SN_M + x_gsu
    z_b2 = par(z_util, z_mach)
    if split:
        z_up = z_b2 + x_main; z_inv = B / (inv_mva / 2) + X_ESS
    else:
        z_up = z_b2 + x_main / n_main; z_inv = B / inv_mva + X_ESS
    return ika(par(z_up, z_inv))
def xpu(pctz, mva, tol=1.0): return pctz * tol / 100.0 * B / mva
def asym_factor(xr, t=2 / 60):          # rms asymmetrical / symmetrical at time t
    tau = xr / (2 * math.pi * 60); return math.sqrt(1 + 2 * math.exp(-2 * t / tau))
XR_MULT = asym_factor(40) / asym_factor(17)
TOL = 0.925
ARR = {  # name: (main %Z, main MVA each, n, split)
    "1 x 400 MVA, 8 %Z": (8, 400, 1, False),
    "1 x 400 MVA, 12 %Z": (12, 400, 1, False),
    "2 x 200 MVA, 12 %Z, tied": (12, 200, 2, False),
    "2 x 200 MVA, 10 %Z, split": (10, 200, 2, True),
    "2 x 200 MVA, 12 %Z, split": (12, 200, 2, True),
    "2 x 200 MVA, 15 %Z, split": (15, 200, 2, True),
}
UTIL = {"500 MVA (A2.3 basis)": 500, "2 GVA": 2000, "10 GVA": 10000,
        "15.06 GVA (63 kA at 138 kV)": math.sqrt(3) * 138 * 63, "infinite bus": float('inf')}
rows = []
for an, (pz, mva, n, sp) in ARR.items():
    for un, u in UTIL.items():
        nom = bus4(u, xpu(8, SN_M), xpu(pz, mva), 1.2 * 300, n, sp)
        tol = bus4(u, xpu(8, SN_M, TOL), xpu(pz, mva, TOL), 1.2 * 300, n, sp)
        wc = bus4(u, xpu(8, SN_M, TOL), xpu(pz, mva, TOL), 1.5 * 300, n, sp)
        rows.append(dict(arrangement=an, utility=un, kA_nominal=round(nom, 1), kA_minus7p5pct_Z=round(tol, 1),
                         kA_worst=round(wc, 1), kA_worst_xr40_equiv=round(wc * XR_MULT, 1)))
for r in rows:
    if r['utility'] in ('15.06 GVA (63 kA at 138 kV)', 'infinite bus', '500 MVA (A2.3 basis)'):
        print(f"{r['arrangement']:28s} {r['utility']:28s} nom {r['kA_nominal']:6.1f}  -7.5%Z {r['kA_minus7p5pct_Z']:6.1f}  "
              f"+inv1.5 {r['kA_worst']:6.1f}  X/R40-equiv {r['kA_worst_xr40_equiv']:6.1f}")
# weakest case, for the other side of the bound (protection sensitivity / voltage)
weak = dict(utility_mva=500, islanded_split_12pct=round(bus4(0, xpu(8, SN_M), xpu(12, 200), 1.2 * 300, 2, True), 1))
print('X/R 40 multiplier', round(XR_MULT, 3), 'weak/islanded', weak)
json.dump(dict(rows=rows, xr_multiplier_40_vs_17=round(XR_MULT, 3), weakest=weak, tiers_kA=[25, 31.5, 40, 50, 63],
               basis="34.5 kV bus 4, kA symmetrical; worst = -7.5 % Z on GSU and main transformers + inverter 1.5 pu x 300 MW"),
          open(os.path.join(HERE, 'a23d_worst_case.json'), 'w'), indent=1)
