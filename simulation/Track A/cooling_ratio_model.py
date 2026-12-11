#!/usr/bin/env python3
"""
A1.3 - First-principles derivation of the facility cooling electrical load
for a liquid-cooled AI data center.

Purpose
-------
Replace four undocumented constants in `smr_bess_sim_v13.py`:

    COOLING_RATIO_BASE = 0.38     # MW cooling per MW IT at steady state
    COOLING_LAG_TAU_S  = 240.0    # "~4 min exponential time constant"
    COOLING_MIN_MW     = 12.0     # "minimum cooling even at zero IT load"
    (and to inform)  the fast / slow MW tier split used by every S1-S7 scenario

Method
------
Bottom-up hydraulic + thermodynamic model of the four cooling power paths in a
direct-to-chip (DTC) liquid-cooled facility, evaluated per MW of IT load
measured at the rack PDU:

    1. TCS  - technology cooling system: CDU secondary pumps -> cold plates
    2. AIR  - fan wall / RDHx handling the residual air-cooled heat fraction
    3. FWS  - facility water system: primary pumps CDU -> heat rejection
    4. HR   - heat rejection: adiabatic dry-cooler fans (+ optional trim chiller)
    5. AUX  - controls, valves, BMS, water treatment

Every pump is sized from a heat balance, not a rule of thumb:
    Vdot = Q / (rho * cp * dT)        [m3/s]
    P_hyd = Vdot * dp                 [W]
    P_elec = P_hyd / (eta_p * eta_m * eta_vfd)

Units are SI throughout. Anything marked ASSUMPTION is an engineering
judgement, not a measured or cited value; see the doc for the sensitivity band.

Author: Track A / A1.3   Date: 2026-09-01
"""

# ----------------------------------------------------------------------------
# 0. REFERENCE DESIGN POINT
# ----------------------------------------------------------------------------
# Matches the constants' existing definition in smr_bess_sim_v13.py, where
# cooling is computed as   cool = clip(gpu * COOLING_RATIO_BASE, ...)
# i.e. the ratio is referenced to the IT/GPU tier, NOT to total facility load.
IT_MW_DESIGN      = 200.0   # GPU/IT tier at design peak [MW], per v12 sweep
RACK_KW           = 130.0   # reference rack, GB200/GB300 NVL72 class [kW]

# ----------------------------------------------------------------------------
# 1. HEAT SPLIT
# ----------------------------------------------------------------------------
# ASSUMPTION. NVL72-class racks cold-plate the GPUs, CPUs and NVSwitch trays;
# DIMMs, PSU sections, NICs/optics and management remain air-cooled.
# Vendor material describes DTC as capturing "the large majority" of rack heat
# but does not publish a single audited number, so this is bounded, not cited.
F_LIQ             = 0.85    # fraction of IT heat captured to the liquid loop
F_LIQ_RANGE       = (0.75, 0.95)

# ----------------------------------------------------------------------------
# 2. FLUID PROPERTIES
# ----------------------------------------------------------------------------
RHO_PG25          = 1030.0  # 25% propylene glycol / water, ~40 C [kg/m3]
CP_PG25           = 3850.0  # [J/kg.K]
RHO_H2O           = 995.0   # treated water, ~45 C [kg/m3]
CP_H2O            = 4180.0  # [J/kg.K]
RHO_AIR           = 1.15    # ~35 C, sea level [kg/m3]
CP_AIR            = 1006.0  # [J/kg.K]

# ----------------------------------------------------------------------------
# 3. LOOP OPERATING POINTS
# ----------------------------------------------------------------------------
# Secondary (TCS) loop. ASHRAE class W45 warm-water operation: 45 C supply.
# dT validated against the Lenovo GB300 NVL72 flow table (see verify_lenovo()).
DT_TCS_K          = 10.0
# Vendor CDU published pressure differential 350-500 kPa (Introl / CDU specs).
DP_TCS_PA         = 350e3

# Primary (FWS) loop, CDU -> dry cooler field.
DT_FWS_K          = 10.0
DP_FWS_PA         = 400e3   # ASSUMPTION: campus header + coil + static

# Pump train efficiency
ETA_PUMP          = 0.70
ETA_MOTOR         = 0.93
ETA_VFD           = 0.97
ETA_PUMP_TRAIN    = ETA_PUMP * ETA_MOTOR * ETA_VFD

# Residual-air path (fan wall / rear-door HX)
DT_AIR_K          = 12.0
DP_AIR_PA         = 250.0   # filters + coil + plenum
ETA_FAN_AIR       = 0.55    # EC plug fan + motor

# Heat rejection: adiabatic dry cooler, axial fans
DT_AIR_HR_K       = 12.0
DP_AIR_HR_PA      = 150.0   # ASSUMPTION: tight-approach coil face dp
ETA_FAN_HR        = 0.50

# Auxiliaries: BMS, control valves, water treatment, adiabatic spray pumps
AUX_KW_PER_MW_IT  = 0.8

# Optional mechanical trim chiller for hours the dry coolers cannot hold
# the 45 C supply setpoint at design ambient.
CHILLER_KW_PER_KW = 0.128   # 0.45 kW/ton at high LWT / low lift
CHILLER_FRACTION  = 0.30    # ASSUMPTION: share of heat through the chiller
                            # at design-day ambient (Phoenix-class site)


# ----------------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------------
def pump_kw_per_mw(rho, cp, dT, dp, eta):
    """Electrical pump power [kW] per MW of heat carried by the loop."""
    vdot = 1.0e6 / (rho * cp * dT)      # m3/s per MW
    return (vdot * dp / eta) / 1000.0   # kW


def fan_kw_per_mw(dT, dp, eta):
    """Electrical fan power [kW] per MW of heat carried by the air stream."""
    mdot = 1.0e6 / (CP_AIR * dT)        # kg/s per MW
    vdot = mdot / RHO_AIR               # m3/s
    return (vdot * dp / eta) / 1000.0   # kW


def cfm(vdot_m3s):
    return vdot_m3s * 2118.88


# ----------------------------------------------------------------------------
# VALIDATION: does DT_TCS_K = 10 K reproduce the published rack flow table?
# ----------------------------------------------------------------------------
def verify_lenovo():
    """Lenovo GB300 NVL72: 45 C supply -> 177 L/min. Back out the implied dT."""
    rack_kw = 142.0                     # GB300 NVL72 nominal
    q_liq_kw = rack_kw * F_LIQ
    vdot = 177.0 / 60.0 / 1000.0        # m3/s
    mdot = vdot * RHO_PG25
    dT = q_liq_kw * 1000.0 / (mdot * CP_PG25)
    return vdot, dT


# ----------------------------------------------------------------------------
# CORE MODEL
# ----------------------------------------------------------------------------
def cooling_ratio(f_liq=F_LIQ, chiller_fraction=0.0, verbose=False):
    """Return (ratio, breakdown_dict) of cooling kW per MW of IT load."""
    q_liq = f_liq            # MW of heat, per MW IT
    q_air = 1.0 - f_liq

    # 1. TCS secondary pumps -- carry only the liquid-captured heat
    p_tcs = q_liq * pump_kw_per_mw(RHO_PG25, CP_PG25, DT_TCS_K,
                                   DP_TCS_PA, ETA_PUMP_TRAIN)

    # 2. Residual air path fans
    p_air = q_air * fan_kw_per_mw(DT_AIR_K, DP_AIR_PA, ETA_FAN_AIR)

    # 3. FWS primary pumps -- carry ALL the heat, including upstream fan/pump work
    q_fws = q_liq + q_air + (p_tcs + p_air) / 1000.0
    p_fws = q_fws * pump_kw_per_mw(RHO_H2O, CP_H2O, DT_FWS_K,
                                   DP_FWS_PA, ETA_PUMP_TRAIN)

    # 4. Heat rejection -- dry cooler fans reject everything the FWS carries
    q_hr = q_fws + p_fws / 1000.0
    p_hr = q_hr * fan_kw_per_mw(DT_AIR_HR_K, DP_AIR_HR_PA, ETA_FAN_HR)

    # 5. Optional trim chiller
    p_chill = chiller_fraction * q_hr * 1000.0 * CHILLER_KW_PER_KW

    # 6. Auxiliaries
    p_aux = AUX_KW_PER_MW_IT

    total = p_tcs + p_air + p_fws + p_hr + p_chill + p_aux
    bd = {"TCS pumps": p_tcs, "Residual air fans": p_air,
          "FWS pumps": p_fws, "Dry-cooler fans": p_hr,
          "Trim chiller": p_chill, "Aux/BMS/controls": p_aux,
          "TOTAL": total}
    if verbose:
        for k, v in bd.items():
            print(f"    {k:<20s} {v:8.2f} kW/MW_IT   ({v/10:5.2f} % of IT)")
    return total / 1000.0, bd


# ----------------------------------------------------------------------------
# TIME CONSTANT
# ----------------------------------------------------------------------------
def time_constant():
    """Power-weighted tau for cooling electrical load following an IT step."""
    # Secondary loop transport time
    racks = IT_MW_DESIGN / (RACK_KW / 1000.0)
    v_rack_L = 60.0          # ASSUMPTION: cold plates + manifolds + hoses
    v_cdu_L = 400.0          # ASSUMPTION: CDU internal volume
    racks_per_cdu = 8.0      # 1.3 MW in-row CDU per 8 racks (HPE reference)
    v_sec_L = racks * v_rack_L + (racks / racks_per_cdu) * v_cdu_L

    vdot_sec_Ls = (IT_MW_DESIGN * F_LIQ) * \
                  (1.0e6 / (RHO_PG25 * CP_PG25 * DT_TCS_K)) * 1000.0
    tau_sec_transport = v_sec_L / vdot_sec_Ls

    # Primary loop transport time. ASSUMPTION: the campus is ZONED - each
    # ~35 MW block has its own adiabatic dry-cooler field ~200 m away, so the
    # transport path is 200 m one way / 400 m round trip, not a single
    # campus-wide header. Headers sized for ~2.5 m/s.
    vdot_pri_m3s = IT_MW_DESIGN * 1.02 * (1.0e6 / (RHO_H2O * CP_H2O * DT_FWS_K))
    area_m2 = vdot_pri_m3s / 2.5
    length_m = 200.0 * 2
    v_pri_m3 = area_m2 * length_m
    tau_pri_transport = v_pri_m3 / vdot_pri_m3s

    # Control lags on top of transport. Dry-cooler fans are controlled on
    # return-water temperature AT THE COOLER, so they see the one-way delay.
    tau_sec = tau_sec_transport + 20.0     # CDU dT control loop
    tau_air = 30.0                         # fan wall responds on air return temp
    tau_pri = tau_pri_transport / 2.0 + 60.0

    _, bd = cooling_ratio(chiller_fraction=CHILLER_FRACTION)
    groups = [(bd["TCS pumps"], tau_sec),
              (bd["Residual air fans"], tau_air),
              (bd["FWS pumps"], tau_pri),
              (bd["Dry-cooler fans"], tau_pri),
              (bd["Trim chiller"], tau_pri)]
    num = sum(p * t for p, t in groups)
    den = sum(p for p, _ in groups)
    return (num / den, tau_sec, tau_air, tau_pri,
            tau_sec_transport, tau_pri_transport, v_sec_L, v_pri_m3, racks)


# ----------------------------------------------------------------------------
# MINIMUM FLOW FLOOR
# ----------------------------------------------------------------------------
def cooling_floor_mw():
    """Cooling electrical load with IT at zero but the plant energised.

    Affinity laws with a realistic VFD turndown limit. Pumps must hold minimum
    turbulent flow in the cold plates; dry-cooler fans idle.
    """
    _, bd = cooling_ratio(chiller_fraction=CHILLER_FRACTION)
    full_mw = bd["TOTAL"] * IT_MW_DESIGN / 1000.0
    pump_min_speed, fan_min_speed = 0.40, 0.30
    # cubic affinity, de-rated for motor/VFD efficiency loss at low speed
    pump_frac = pump_min_speed ** 3 / 0.80
    fan_frac = fan_min_speed ** 3 / 0.80
    floor = (
        (bd["TCS pumps"] + bd["FWS pumps"]) * pump_frac +
        (bd["Residual air fans"] + bd["Dry-cooler fans"]) * fan_frac +
        bd["Aux/BMS/controls"] * 1.0
    ) * IT_MW_DESIGN / 1000.0
    return floor, full_mw


# ----------------------------------------------------------------------------
# DOWNSTREAM IMPACT
# ----------------------------------------------------------------------------
RECTIFIER_EFF = 0.97
NETWORK_BASE_MW = 18.0
NETWORK_GPU_FRAC = 0.03
FACILITY_BOP_MW = 6.0


def facility(gpu_mw, ratio, cool_min):
    cool = max(cool_min, min(gpu_mw * ratio, 100.0))
    net = NETWORK_BASE_MW + gpu_mw * NETWORK_GPU_FRAC
    gpu_ac = gpu_mw / RECTIFIER_EFF
    total = gpu_ac + cool + net + FACILITY_BOP_MW
    fast = gpu_ac                      # only the IT tier slews in seconds
    # PUE denominator is TOTAL IT power (compute + network + storage), not GPU
    # alone - getting this wrong is how a liquid-cooled design "reads" as 1.28.
    it_total = gpu_ac + net
    return dict(total=total, cool=cool, net=net, gpu_ac=gpu_ac,
                fast=fast, fast_frac=fast / total,
                pue=total / it_total, pue_gpu_only=total / gpu_mw)


def stored_heat_and_critical_cooling():
    """Thermal energy parked in the loops, and the cooling load that CANNOT be
    shed with the GPUs. Feeds C3's critical-MW denominator."""
    (_, _, _, _, _, _, v_sec_L, v_pri_m3, _) = time_constant()
    e_sec_J = (v_sec_L / 1000.0) * RHO_PG25 * CP_PG25 * DT_TCS_K
    e_pri_J = v_pri_m3 * RHO_H2O * CP_H2O * DT_FWS_K
    e_MWh = (e_sec_J + e_pri_J) / 3.6e9

    _, bd = cooling_ratio(chiller_fraction=CHILLER_FRACTION)
    # Immediately after a GPU shed the loops are still hot: pumps must stay at
    # full flow (cold plates have seconds of thermal margin), fans throttle.
    crit_kw_per_mw = bd["TCS pumps"] + bd["FWS pumps"] \
        + 0.5 * bd["Dry-cooler fans"] + bd["Aux/BMS/controls"]
    return e_MWh, crit_kw_per_mw, crit_kw_per_mw * IT_MW_DESIGN / 1000.0


# ----------------------------------------------------------------------------
if __name__ == "__main__":
    print("=" * 78)
    print("A1.3  COOLING LOAD DERIVATION  --  liquid-cooled AI data center")
    print("=" * 78)

    v, dT = verify_lenovo()
    print(f"\n[VALIDATION] Lenovo GB300 NVL72 published point: 177 L/min @ 45 C")
    print(f"  implied cold-plate dT at f_liq={F_LIQ}: {dT:.1f} K"
          f"   (model assumes {DT_TCS_K:.0f} K)  -> "
          f"{'AGREES' if abs(dT-DT_TCS_K) < 1.5 else 'CHECK'}")

    print(f"\n[UNIT CHECKS]")
    print(f"  TCS  flow  {1e6/(RHO_PG25*CP_PG25*DT_TCS_K)*1000:6.2f} L/s per MW_liq")
    print(f"  FWS  flow  {1e6/(RHO_H2O*CP_H2O*DT_FWS_K)*1000:6.2f} L/s per MW")
    print(f"  HR   air   {cfm(1e6/(CP_AIR*DT_AIR_HR_K)/RHO_AIR):9.0f} cfm per MW")
    print(f"  air-path fan specific power "
          f"{fan_kw_per_mw(DT_AIR_K, DP_AIR_PA, ETA_FAN_AIR)*1000/cfm(1e6/(CP_AIR*DT_AIR_K)/RHO_AIR):.3f} W/cfm"
          f"   (DOE bench: 1.25 std / 0.75 good / 0.50 better)")

    print(f"\n[CASE A] Chillerless: adiabatic dry cooler, W45 warm water")
    ra, _ = cooling_ratio(chiller_fraction=0.0, verbose=True)
    print(f"  -> ratio = {ra:.4f}")

    print(f"\n[CASE B] Design day: {CHILLER_FRACTION:.0%} of heat through trim chiller")
    rb, bdb = cooling_ratio(chiller_fraction=CHILLER_FRACTION, verbose=True)
    print(f"  -> ratio = {rb:.4f}")

    print(f"\n[CASE C] Full mechanical cooling (bounding, chiller carries all)")
    rc, _ = cooling_ratio(chiller_fraction=1.0, verbose=True)
    print(f"  -> ratio = {rc:.4f}")

    print(f"\n[SENSITIVITY] liquid capture fraction, design-day case")
    for f in (0.75, 0.80, 0.85, 0.90, 0.95):
        r, _ = cooling_ratio(f_liq=f, chiller_fraction=CHILLER_FRACTION)
        print(f"  f_liq = {f:.2f}  ->  ratio {r:.4f}")

    print(f"\n[SENSITIVITY] dominant uncertainty, design-day case")
    g = globals()
    for name, lo, hi in (("DP_TCS_PA", 250e3, 500e3),
                         ("DP_FWS_PA", 300e3, 600e3),
                         ("DP_AIR_HR_PA", 100.0, 250.0),
                         ("DP_AIR_PA", 150.0, 400.0),
                         ("CHILLER_FRACTION", 0.0, 0.60)):
        orig = g[name]
        g[name] = lo
        r_lo, _ = cooling_ratio(chiller_fraction=g["CHILLER_FRACTION"])
        g[name] = hi
        r_hi, _ = cooling_ratio(chiller_fraction=g["CHILLER_FRACTION"])
        g[name] = orig
        print(f"  {name:<18s} [{lo:>8.0f} .. {hi:>8.0f}]  ->  "
              f"ratio {r_lo:.4f} .. {r_hi:.4f}   (span {abs(r_hi-r_lo):.4f})")

    print(f"\n[TIME CONSTANT]")
    (tau, ts, ta, tp, tst, tpt, vsec, vpri, racks) = time_constant()
    print(f"  racks at {RACK_KW:.0f} kW               {racks:.0f}")
    print(f"  secondary loop inventory        {vsec/1000:.1f} m3")
    print(f"  secondary transport time        {tst:.0f} s   (+20 s control -> {ts:.0f} s)")
    print(f"  primary loop inventory          {vpri:.0f} m3")
    print(f"  primary round-trip transport    {tpt:.0f} s   "
          f"(fans see one-way {tpt/2:.0f} s, +60 s control -> {tp:.0f} s)")
    print(f"  air path                        {ta:.0f} s")
    print(f"  POWER-WEIGHTED tau              {tau:.0f} s   (current constant 240 s)")

    print(f"\n[MINIMUM FLOW FLOOR]")
    floor, full = cooling_floor_mw()
    print(f"  cooling load at IT = {IT_MW_DESIGN:.0f} MW      {full:.1f} MW")
    print(f"  floor at IT = 0, plant energised {floor:.2f} MW  (current constant 12 MW)")

    print(f"\n[DOWNSTREAM IMPACT at GPU = {IT_MW_DESIGN:.0f} MW]")
    old = facility(IT_MW_DESIGN, 0.38, 12.0)
    new = facility(IT_MW_DESIGN, rb, floor)
    print(f"  {'':<22s}{'OLD (0.38)':>14s}{'NEW':>14s}")
    for k, lab in (("cool", "cooling MW"), ("total", "facility total MW"),
                   ("fast", "fast-slewing MW"), ("fast_frac", "fast fraction"),
                   ("pue", "PUE (design pt)"),
                   ("pue_gpu_only", "  [GPU-only denom]")):
        f1, f2 = old[k], new[k]
        fmt = "{:>14.3f}" if k.startswith(("fast_f", "pue")) else "{:>14.1f}"
        print(f"  {lab:<22s}" + fmt.format(f1) + fmt.format(f2))
    print(f"  UFLS S1 block (10% total)  {0.10*old['total']:>13.1f} {0.10*new['total']:>13.1f}  MW")
    print(f"  UFLS S2 block (15% total)  {0.15*old['total']:>13.1f} {0.15*new['total']:>13.1f}  MW")

    print(f"\n[STORED HEAT / NON-SHEDDABLE COOLING]")
    e_mwh, crit_kw, crit_mw = stored_heat_and_critical_cooling()
    print(f"  thermal energy parked in the loops   {e_mwh:.2f} MWh-thermal")
    print(f"  cooling that cannot shed with GPUs   {crit_kw:.1f} kW per MW_IT"
          f"  -> {crit_mw:.1f} MW at design")
    print(f"  (cold plates have seconds of margin: TCS+FWS pumps are critical load)")

    print(f"\n[RIDE-THROUGH DENOMINATOR]  critical tier = cooling + network + BOP")
    for lab, d, c in (("OLD", old, old["cool"]), ("NEW", new, crit_mw)):
        crit = c + d["net"] + FACILITY_BOP_MW
        print(f"  {lab}: critical-support MW (no GPUs) = {crit:.1f}"
              f"   -> 200 MWh holds {200.0/crit:.1f} h")
    print("=" * 78)
