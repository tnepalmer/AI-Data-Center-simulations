#!/usr/bin/env python3
"""
a23d_bus4_aic.py -- A2.3-d (7 Oct 2026): is the 34.5 kV campus MV bus inside a
standard 40 kA switchgear rating, and what makes it so?

A2.3 found 38.4 kA at bus 4 against the 40 kA top tier of 38 kV metal-clad (4 %
margin) with a 500 MVA utility.  Two things in that model are carried forward
from placeholders and both are on the fault path (sources -> bus 4):
  * L_MV, the 138/34.5 kV main transformer, is x = 0.008 pu on 500 MVA.  A real
    400 MVA unit at 8-12 %Z is 0.10-0.15 pu -- 12-19x larger.  It was never
    derived (A2.3: "main transformer - unchanged").
  * L_SMR, the 13.8/138 kV GSU, is x = 0.020 pu.  A2.1 assumed 8 %Z on the
    machine's MVA (0.104 pu on 500).
And the utility short-circuit level (500 MVA) is an assumption; a 138 kV bus is
commonly 2-10 GVA.  This sweeps all three, and the bus split A2.3 recommended.

Bus-4 three-phase symmetrical fault current, Thevenin at bus 4, by the same
reduction a23_fault_study.zbus performs for this radial source network:
  utility (at bus 3) --L_Grid-- bus 2 --GSU-- machine X''d (bus 1)
  bus 2 --main xfmr-- bus 4 ;  inverter fleet at the ESS bus (behind L_ESS).
Base 500 MVA, 34.5 kV.  Inverter fleet contributes 1.2 pu of its rating
(current-limited) -- modelled as a source of rating*1.2 MVA, as A2.3 did (300 MVA).
Writes Track A/a23d_bus4_aic.json.
"""
import json, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
B, KV = 500.0, 34.5
XD2, SN_M = 0.23, 383.3                      # A2.3 machine (largest, Natrium-class)
X_GRID, X_ESS = 0.005, 0.004                 # L_Grid, L_ESS as carried

def ika(z):            # z in pu on 500 MVA
    return B / (math.sqrt(3) * KV * z)

def par(*zs):
    zs = [z for z in zs if z is not None and z < 1e8]
    return 1.0 / sum(1.0 / z for z in zs)

def bus4(util_mva, x_gsu, x_main, inv_mva, n_main=1, split=False):
    """split=True: two normally-open sections, each fed by one of n_main=2 main
    transformers and half the inverter fleet; returns the duty of ONE section."""
    z_util = B / util_mva + X_GRID if util_mva > 0 else 1e9
    z_mach = XD2 * B / SN_M + x_gsu
    z_b2 = par(z_util, z_mach)
    if split:
        z_up = z_b2 + x_main               # one transformer per section
        z_inv = B / (inv_mva / 2) + X_ESS
    else:
        z_up = z_b2 + x_main / n_main
        z_inv = B / inv_mva + X_ESS
    return ika(par(z_up, z_inv))

def xpu(pctz, mva):
    return pctz / 100.0 * B / mva

rows = []
INV = 1.2 * 300.0                            # 300 MW fleet (G2/G5 max) at 1.2 pu
for util in (500, 1500, 2000, 5000, 10000):
    r = dict(utility_mva=util)
    r["record_model"] = round(bus4(util, 0.020, 0.008, 300.0), 1)          # A2.3 exactly (300 MVA fleet)
    r["gsu8_main_1x400_8pct"] = round(bus4(util, xpu(8, SN_M), xpu(8, 400), INV), 1)
    r["gsu8_main_1x400_12pct"] = round(bus4(util, xpu(8, SN_M), xpu(12, 400), INV), 1)
    r["gsu8_main_2x200_12pct_tied"] = round(bus4(util, xpu(8, SN_M), xpu(12, 200), INV, n_main=2), 1)
    r["gsu8_main_2x200_12pct_split"] = round(bus4(util, xpu(8, SN_M), xpu(12, 200), INV, split=True), 1)
    r["gsu8_main_2x200_10pct_split"] = round(bus4(util, xpu(8, SN_M), xpu(10, 200), INV, split=True), 1)
    rows.append(r)
    print(r)
# islanded (utility 0) for completeness
isl = dict(utility_mva=0,
           record_model=round(bus4(0, 0.020, 0.008, 300.0), 1),
           gsu8_main_2x200_12pct_split=round(bus4(0, xpu(8, SN_M), xpu(12, 200), INV, split=True), 1))
print(isl)
json.dump(dict(rows=rows, islanded=isl, tier_kA=[25, 31.5, 40],
               notes="kA symmetrical at the 34.5 kV bus; inverter fleet 1.2 x 300 MW unless 'record_model'"),
          open(os.path.join(HERE, "a23d_bus4_aic.json"), "w"), indent=1)
