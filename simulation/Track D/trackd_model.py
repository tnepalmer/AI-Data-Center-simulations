#!/usr/bin/env python3
"""
trackd_model.py — Track D economics model (D1-b, D1-c, D1-d, D2-a, D2-c, D2-d, D3).

One input table, every row a LOW–HIGH range with a provenance class:
    sourced   a number a source states        (Track D/research/*.md carries the URL)
    derived   arithmetic on sourced numbers   (the note shows it)
    assumed   an engineering assumption       (no source)
    policy    a CHOSEN number, not a model output (Nathan's call, or the F1 basis)
    project   a figure this project measured or decided (Track A/C/F/D records)

Outputs are ranges three ways, and they are not the same thing:
    stack-low / stack-high   every input at its low (high) end at once — the envelope
    P10 / P50 / P90          Monte Carlo, each input independent UNIFORM over its range
                             (the uniform shape and the independence are assumptions)
    mid                      every input at its midpoint (the tornado's pivot)

Run:  python trackd_model.py            -> trackd_results.json, trackd_model.xlsx,
                                           trackd_tornado.png, trackd_d3_curve.png
"""
import json, os, math, copy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RNG = np.random.default_rng(20261001)
N_MC = 4000

# ═══════════════════════════════════════════════════════════════════════════
#  CAMPUS (project constants — Track A A1 Rev 1.0, D-1, A9)
# ═══════════════════════════════════════════════════════════════════════════
CAMPUS = dict(
    facility_mw=237.29,      # LOAD_S7, Track A.  14 Oct 2026: GPU tier = 199.9 MW rack count, so
                             # 199.9 x 1.103 + 16.8 = 237.29 (was 249.97 on the 211.4 MW nameplate fill)
    it_mw=199.9,             # 1,408 racks x 142 kW (GB300 NVL72), Track A A1.2
    racks=1408, gpus=101376, halls=8, hall_mw=24.99,
    land_acres=89.0,         # A9.1 — set by the 300 m EPZ, not the equipment
    pcs_mw=275.0,            # D-1 grid-forming inverter (designed to the 6-cycle worst case)
    flywheel_mw=42.5,        # configuration of record (CleanSource 42.5 MW)
    shed_mw=141.2,           # 199.9 MW GPU - 58.7 MW checkpoint, both at the rack PDU.  14 Oct 2026:
                             # was 149.3 (211.4 - 62.1, on the withdrawn 0.945 factor), before that 152.7
    checkpoint_gpu_mw=58.7,  # Track A emergency-checkpoint IT floor (A1.5, MW at the PDU, IT basis)
    checkpoint_ac_mw=58.7,   # same as checkpoint_gpu_mw: RECTIFIER_EFF = 1.0 (A1.1), no stage between
                             # the 480 VAC GPU bus and the PDU.  Was 62.1 = 58.7 / 0.945, withdrawn 14 Oct
)

REACTORS = {
    "NuScale":  dict(mwe=308.0, label="NuScale VOYGR-4 (4 x 77 MWe)", fuel="LEU",
                     islanded_dark_h=25.6, scram_dark_h=25.6, partial_avail_mw=231.0, partial_h=641.0,
                     campus_dark_events=(0.067, 0.128),
                     life_yr=60, life_alt_yr=None, cycle_months=(18, 21), refuel_outage_d=10.0,
                     cf_vendor=0.95, basis="sourced: NuScale NPM technical specifications "
                     "(60-yr design life, 18-21 month cycle, 10-day outage, >95 % CF)"),
    "BWRX-300": dict(mwe=300.0, label="GE-Hitachi BWRX-300 (1 unit)", fuel="LEU",
                     islanded_dark_h=465.0, scram_dark_h=105.0, partial_avail_mw=None, partial_h=0.0,
                     campus_dark_events=(0.40, 0.40),
                     life_yr=60, life_alt_yr=None, cycle_months=(12, 24), refuel_outage_d=None,
                     cf_vendor=None, basis="sourced: GE Vernova BWRX-300 General Description "
                     "005N9751 (60-yr design life); 12-24 month cycles (ORNL/arXiv 2504.02599 "
                     "survey). Outage duration and CF not published -> 0.93 CF and F1's 360 h/yr "
                     "refuelling kept as `assumed`"),
    "Natrium":  dict(mwe=345.0, label="TerraPower Natrium (345 MWe continuous)", fuel="HALEU",
                     islanded_dark_h=465.0, scram_dark_h=105.0, partial_avail_mw=None, partial_h=0.0,
                     campus_dark_events=(0.40, 0.40),
                     life_yr=60, life_alt_yr=80, cycle_months=(18, 24), refuel_outage_d=None,
                     cf_vendor=0.90, basis="sourced: 60-yr design life and 18-24 month cycle, "
                     ">90 % CF (arXiv 2504.02599 survey); TerraPower: 'operational lifespan of "
                     "up to 80 years' (Natrium Technology) -> carried as a sensitivity"),
}
# 7 Oct 2026 (Nathan: model the reactors on their own published life cycles).
# Design life is 60 years for all three on the vendors' own documents, which is
# the F1 policy basis -- so the reactor CRF does not move.  Natrium's "up to 80"
# is an extension claim, carried as `life_alt_yr`.  The nameplate LCOE now uses
# each vendor's stated capacity factor where one is published.


def partial_short(rx, load):
    """MW the campus is short while one NuScale module refuels (231 MWe left).
    F1 quoted 19 MW at the 250 MW design load; at the average load it can be zero
    (review, 1 Oct: at load factor 0.875 the campus draws 219 MW < 231)."""
    if rx["partial_avail_mw"] is None:
        return 0.0
    return max(0.0, load - rx["partial_avail_mw"])
# islanded_dark_h: F1 (Track F) — single units 465 h/yr = 360 h refuelling + 105 h scram
#   (0.40 scrams/unit-yr x ~262.5 h to full power).
# NuScale (audit 14 Oct 2026): F1 carried 105 h/yr, the per-UNIT scram figure, before F5
#   measured the site-wide common-cause share.  A module scram leaves 231 MWe, so only
#   site-wide events darken the campus: 0.067-0.128 events/yr (below) x 262.5 h = 17.6-33.6 h,
#   carried at the mid 25.6 h.  Staggered refuelling never darkens it (partial, below).
# scram_dark_h: the scram-only part, used for architecture C's interim (no refuelling falls
#   inside it: first refuelling is 18-24 months after criticality, F1).
# partial: NuScale staggered refuelling 26.7 d/yr (641 h) at 231 MWe (F1, project); short only if load > 231.
# campus_dark_events: F0-a scram rate 0.40 /unit-yr (project, 323 outages / 495 unit-yr).
#   NuScale: 4 modules x 0.40 x f, f = 0.042-0.080 site-wide share (F5, project) -> 0.067-0.128 /yr.

# ═══════════════════════════════════════════════════════════════════════════
#  INPUTS — (low, high, unit, provenance, note)
# ═══════════════════════════════════════════════════════════════════════════
def R(lo, hi, unit, prov, note):
    return dict(low=float(lo), high=float(hi), unit=unit, prov=prov, note=note)

INPUTS = {
    # ── reactor capital (all-in project basis where that is what exists) ──
    "occ_NuScale":   R(14000, 17000, "$/kWe", "assumed",
                       "OVERNIGHT basis: CFPP $9.3B/462 MWe = $20,130/kWe is all-in INCLUDING financing, and charging it at an 8% CRF would count financing twice (review, 1 Oct). No split is published; 14-17k is the research note's assumed overnight band. VOYGR-4 shares fixed cost over 4 modules not 6 -> skew high."),
    "occ_BWRX-300":  R(14000, 19000, "$/kWe", "derived",
                       "low: OPG Darlington follow-on unit C$4.4B (units 2-4) PLUS the C$1.6B shared site systems, since this campus has ONE unit and pays its own site = C$6.0B / 300 MWe x FX 0.70 (audit 14 Oct 2026: the old low of $10,300 used units 2-4 without the site systems); high: OPG unit 1 C$7.7B incl. site systems x FX 0.74. If site systems scale with unit count (1/4 share) the low would be ~$11,200: carried as a sensitivity, not the basis."),
    "occ_Natrium":   R(11600, 17400, "$/kWe", "derived/assumed",
                       "low: Kemmerer ~$4B / 345 MWe continuous (derived; DOE pays half, a commercial buyer would not); high: +50% FOAK overrun allowance (assumed). 500 MWe boost earns nothing with no export."),
    "fom_reactor":   R(118, 216, "$/kW-yr", "sourced", "INL 2024 / EIA AEO2026 / Idaho Power IRP (2022-25$)"),
    "vom_reactor":   R(2.2, 3.3, "$/MWh", "sourced", "INL 2024 (2.2-2.8) widened to 3.3"),
    "fuel_LEU":      R(10.0, 12.1, "$/MWh", "sourced", "INL 2024, LEU SMR"),
    "fuel_HALEU":    R(19.0, 36.0, "$/MWh", "derived", "assumed burnup 100-150 MWd/kg and fabrication $2-10k/kgHM"),
    # ── storage, fast layer, shed ──
    "pcs_gfl":       R(176, 288, "$/kW", "sourced/derived", "NREL 2024 PCS line to PNNL/Mongird"),
    "gfm_premium":   R(0, 100, "$/kW", "sourced", "Modo (parity, NEM) to Thunder Said (+$100/kW)"),
    "bess_mwh":      R(200, 750, "MWh", "project/assumed",
                       "low: right-sized (Track C: 13.2 MWh shutdown + ~10 h fabric hold); high: 749 MWh, configuration of record as simulated. Plot-plan basis 551 MWh at 275 MW (2-h Megapack 2 XL) is inside."),
    "dc_block":      R(175, 241, "$/kWh", "derived",
                       "low: BNEF US turnkey $219/kWh (4-h) less PCS share ~$44/kWh; high: NREL energy-scaling $241/kWh. US tariff exposure skews high (Lazard 2026)."),
    "flywheel":      R(392, 600, "$/kW", "derived/sourced", "DOE FEMP flywheel UPS escalated to 2024$ ($392-409) to DRUPS comparator ($400-600)"),
    "sscb_count":    R(60, 90, "devices", "derived", "149.3 MW / ~2 MW per device (1000 VDC-rated, 2.5 kA, on an 800 VDC bus; D0-c) with grouping slack"),
    "sscb_unit":     R(20e3, 150e3, "$/device", "assumed", "PLACEHOLDER pending vendor quote: 2-5x a mechanical DC breaker (Atom Power claim)"),
    "dtt_system":    R(1e6, 4e6, "$", "assumed", "PLACEHOLDER: redundant trip IEDs, PRP GOOSE network, row I/O"),
    # ── data-center facility (benchmark, $/MW of IT) ──
    "facility_per_mw": R(15e6, 20e6, "$/MW IT", "sourced (secondary)",
                       "AI-optimised liquid-cooled build, excl. IT and land (Goldman via COR, May 2026); C&W US 2026 $17.6M inside. Includes conventional UPS/gensets this design replaces -> conservative."),
    # ── interconnection (architecture A; deferred in C) ──
    "sub_138":       R(14.4e6, 25.8e6, "$", "sourced", "new 138 kV BAAH station for a 300 MW customer (Dayton 'Union', PJM)"),
    "line_miles":    R(1, 5, "mi", "assumed", "tap length to the nearest 138 kV circuit"),
    "line_per_mile": R(2.1e6, 6.5e6, "$/mi", "sourced/derived", "MISO MTEP21 escalated to CenterPoint short-tap (ERCOT)"),
    "netupg_ERCOT":  R(0, 120, "$/kW", "assumed", "ERCOT recovers most upgrades through TCOS (assumed); high allows SB 6 cost shift"),
    "netupg_PJM":    R(86, 296, "$/kW", "derived", "three PJM data-center interconnections"),
    "sb6_study_fee": R(100e3, 100e3, "$", "sourced", "PUCT 58481 (16 TAC 25.194, adopted 18 Sep 2026): $100k interconnection study fee (ERCOT only)"),
    "sb6_security_yr": R(1, 4, "yr", "assumed",
                       "PUCT 58481: $50k/MW is SECURITY, not a fee (adopted rule; White & Case). Released 20 % at energisation, the rest in 20 % steps on billing-demand milestones. Charged here as the cost of capital tied up for this many years (audit 14 Oct 2026: was charged as a $12.5 M sunk fee)."),
    # ── firm backup service, $/kW-yr on ~250 MW (architecture A) ──
    "firm_ERCOT":    R(0, 68.55, "$/kW-yr", "sourced/assumed",
                       "low: 4CP intervals avoided (reactor rarely out at peak); high: postage-stamp $68.55/kW-yr billed on the withdrawal limit"),
    "firm_PJM":      R(195, 295, "$/kW-yr", "derived",
                       "NITS $76.4/kW-yr + capacity $325/MW-d ($118.6/kW-yr) to PJM-avg transmission + DOM capacity $444/MW-d (D2-b)"),
    "energy_ERCOT":  R(37, 65, "$/MWh", "sourced/assumed", "import energy during reactor outages (D2-b Case G energy)"),
    "energy_PJM":    R(50, 68, "$/MWh", "sourced/assumed", "D2-b Case G energy"),
    "land_ERCOT":    R(2500, 11000, "$/acre", "sourced", "rural Texas (reactor site)"),
    "land_PJM":      R(294e3, 330e3, "$/acre", "derived", "QTS Salem Twp, adjacent to Susquehanna NPP"),
    # ── gas backup (single-unit option only) ──
    "gas_capex":     R(1150, 2500, "$/kW", "sourced", "frame CT to RICE, 2027-30 COD"),
    "gas_fom":       R(7.2, 36.8, "$/kW-yr", "derived", "CT to RICE envelope"),
    "gas_heat_rate": R(8.3, 11.2, "MMBtu/MWh", "sourced", "RICE 8,295 to SCCT 11,175 Btu/kWh HHV"),
    "gas_price":     R(2.5, 5.0, "$/MMBtu", "assumed", "Henry Hub band"),
    # ── operations and value ──
    "load_factor":   R(0.80, 0.95, "-", "assumed", "average campus load / full-campus facility load (237.3 MW since 14 Oct 2026; was 250)"),
    "gpu_hour":      R(2.25, 10.50, "$/GPU-h", "sourced", "D-3: B200 36-month commitment to GB200 on-demand (2026); base case is the LOW end"),
    "ckpt_interval": R(0.5, 4.0, "h", "assumed", "training checkpoint interval; rollback = half an interval of the whole cluster"),
    "restart_h":     R(0.5, 2.0, "h", "assumed", "cluster restart after a campus-dark event"),
    "interim_months":R(0, 24, "months", "project/assumed", "architecture C islanded interim; F1 NuScale/PJM = 10 months"),
    "bess_fom":      R(10, 20, "$/kW-yr", "sourced/assumed", "EXCLUDING augmentation (the $53 high end in the database includes it; augmentation is the separate 'fade' line, so including it here would count it twice). High end assumed."),
    "fade":          R(0.01, 0.025, "1/yr", "sourced", "LFP capacity fade, ~1 cycle/day"),
    "unit_xfmr":     R(75900, 218100, "$/unit installed", "derived/assumed",
                       "3000 kVA pad-mount transformer $50.6-109.1k (D1a database: Geneva IL 2025 bids) x 1.5-2.0 installation (assumed). Used only for the S6 loss-of-life term."),
}

POLICY = dict(
    discount=0.08,           # F1 basis — POLICY, sensitivity 6% / 10%
    life_reactor=60, life_gas=30,   # F1 basis — POLICY; per-reactor life now from REACTORS (vendor)
    reactor_life_basis="vendor",    # "vendor" (REACTORS[life_yr]) | "policy" (life_reactor) | "alt" (life_alt_yr)
    s6_events_per_yr=8760,          # Nathan 7 Oct: S6 training<->inference switches HOURLY — POLICY
    life_bess=15, life_flywheel=20, life_shed=20, life_tie=40, life_facility=20,   # assumed
)


def crf(r, n):
    return r * (1 + r) ** n / ((1 + r) ** n - 1)


def reactor_life(design):
    rx = REACTORS[design]; b = POLICY.get("reactor_life_basis", "vendor")
    if b == "policy":
        return POLICY["life_reactor"]
    if b == "alt" and rx.get("life_alt_yr"):
        return rx["life_alt_yr"]
    return rx.get("life_yr") or POLICY["life_reactor"]


def t6_bank_capex(x):
    """Hall transformer bank (T6 / unit-substation transformers), 12 per hall (11+1, A2.2)."""
    return CAMPUS["halls"] * 12 * x["unit_xfmr"]


def mid(k):
    return 0.5 * (INPUTS[k]["low"] + INPUTS[k]["high"])


def point(where="mid"):
    """A dict of input values: 'mid', 'low', 'high'."""
    if where == "mid":
        return {k: mid(k) for k in INPUTS}
    return {k: INPUTS[k][where] for k in INPUTS}


# ═══════════════════════════════════════════════════════════════════════════
#  D1-b  CAPEX
# ═══════════════════════════════════════════════════════════════════════════
def capex(x, design, arch="A", region="ERCOT", gas_mw=0.0):
    """Line items in $. arch 'A' = grid-tied from day one; 'C' = island first,
    tie added when the queue clears (same endpoint; the tie is DEFERRED, so its
    nominal cost is identical and only its timing differs — see interim())."""
    rx = REACTORS[design]
    c = CAMPUS
    L = {}
    L["reactor"] = rx["mwe"] * 1e3 * x[f"occ_{design}"]
    L["bess_pcs"] = c["pcs_mw"] * 1e3 * (x["pcs_gfl"] + x["gfm_premium"])
    L["bess_energy"] = x["bess_mwh"] * 1e3 * x["dc_block"]
    L["flywheel"] = c["flywheel_mw"] * 1e3 * x["flywheel"]
    L["fast_shed"] = x["sscb_count"] * x["sscb_unit"] + x["dtt_system"]
    L["facility"] = c["it_mw"] * x["facility_per_mw"]
    L["land"] = c["land_acres"] * x[f"land_{region}"]
    tie = (x["sub_138"] + x["line_miles"] * x["line_per_mile"]
           + c["facility_mw"] * 1e3 * x[f"netupg_{region}"]
           + (x["sb6_study_fee"] + c["facility_mw"] * 50e3
              * (1 - (1 + POLICY["discount"]) ** (-x["sb6_security_yr"]))
              if region == "ERCOT" else 0.0))
    L["grid_tie"] = tie            # same nominal in A and C; C pays it later
    if gas_mw:
        L["gas_backup"] = gas_mw * 1e3 * x["gas_capex"]
    return L


def per_unit(total):
    c = CAMPUS
    return dict(per_mw_it=total / c["it_mw"], per_rack=total / c["racks"],
                per_gpu=total / c["gpus"])


# ═══════════════════════════════════════════════════════════════════════════
#  D2  annual costs, LCOE and lost GPU time
# ═══════════════════════════════════════════════════════════════════════════
def gpu_hour_value(x):
    return CAMPUS["gpus"] * x["gpu_hour"]          # $ per campus-dark hour


def annual(x, design, arch="A", region="ERCOT", r=None, gas_mw=0.0):
    r = POLICY["discount"] if r is None else r
    rx = REACTORS[design]; c = CAMPUS; P = POLICY
    L = capex(x, design, arch, region, gas_mw)
    load = c["facility_mw"] * x["load_factor"]
    # energy the campus actually consumes from the reactor — NO EXPORT (D-5)
    out_h = rx["islanded_dark_h"]
    short = partial_short(rx, load)
    mwh_reactor = load * (8760 - out_h) - short * rx["partial_h"]
    fuel = x["fuel_HALEU"] if rx["fuel"] == "HALEU" else x["fuel_LEU"]
    A = {}
    A["reactor_capital"] = L["reactor"] * crf(r, reactor_life(design))
    A["reactor_fom"] = rx["mwe"] * 1e3 * x["fom_reactor"]
    A["reactor_vom_fuel"] = mwh_reactor * (x["vom_reactor"] + fuel)
    A["bess_capital"] = (L["bess_pcs"] + L["bess_energy"]) * crf(r, P["life_bess"])
    A["bess_fom"] = c["pcs_mw"] * 1e3 * x["bess_fom"]
    A["bess_fade"] = x["fade"] * x["bess_mwh"] * 1e3 * x["dc_block"]   # augmentation
    A["flywheel_capital"] = L["flywheel"] * (crf(r, P["life_flywheel"]) + 0.015)   # + O&M 1.5 % of capex /yr (assumed)
    A["fast_shed"] = L["fast_shed"] * crf(r, P["life_shed"])
    if arch in ("A", "C"):
        A["tie_capital"] = L["grid_tie"] * crf(r, P["life_tie"])
        A["firm_service"] = c["facility_mw"] * 1e3 * x[f"firm_{region}"]
        A["import_energy"] = (load * out_h + short * rx["partial_h"]) \
            * x[f"energy_{region}"]
    # D2-c, made a cost line 7 Oct 2026 (S6 frequency set to HOURLY by Nathan):
    # the hall transformers' insulation life shortens from the IEC 60076-7 normal
    # 20.5 yr to t6_ageing(...)['life_years']; priced as the change in the bank's
    # capital recovery.  An UPPER BOUND (t6_ageing's steady-state hot spot).
    _base = t6_ageing(0)["life_years"]; _new = t6_ageing(P.get("s6_events_per_yr", 0))["life_years"]
    A["t6_loss_of_life"] = t6_bank_capex(x) * (crf(r, _new) - crf(r, _base))
    if gas_mw:
        A["gas_capital"] = L["gas_backup"] * crf(r, P["life_gas"])
        A["gas_fom"] = gas_mw * 1e3 * x["gas_fom"]
        A["gas_fuel"] = load * out_h * x["gas_heat_rate"] * x["gas_price"]
    mwh_campus = load * 8760
    return A, mwh_reactor, mwh_campus


def lcoe(x, design, r=None):
    """D2-a: the reactor's levelised cost three ways.
    nameplate  — at 93% CF of MWe, the way an exporting plant is quoted (Lazard-comparable)
    delivered  — over the MWh the campus actually uses (no export): headroom is a cost
    """
    A, mwh_reactor, _ = annual(x, design, arch="island", r=r)
    rx = REACTORS[design]
    cost = A["reactor_capital"] + A["reactor_fom"]
    fuel = x["fuel_HALEU"] if rx["fuel"] == "HALEU" else x["fuel_LEU"]
    nameplate_mwh = rx["mwe"] * 8760 * (rx.get("cf_vendor") or 0.93)   # vendor CF where published
    return dict(
        nameplate=(cost + nameplate_mwh * (x["vom_reactor"] + fuel)) / nameplate_mwh,
        delivered=(cost + A["reactor_vom_fuel"]) / mwh_reactor,
        headroom_ratio=rx["mwe"] * 8760 * (rx.get("cf_vendor") or 0.93) / mwh_reactor,
    )


def dark_hours(design, arch, region, x):
    """Campus-dark hours per year. F-11 table (project): grid-tied dark hours
    = reactor-outage hours x (1 - c). C: islanded through the interim, then A."""
    c_tie = {"ERCOT": 0.9956, "PJM": 0.9984, "PJM_interim": 0.9077}[region]   # F-11
    rx = REACTORS[design]
    if arch == "A":
        return rx["islanded_dark_h"] * (1 - c_tie)
    if arch == "island":
        return rx["islanded_dark_h"]
    raise ValueError(arch)


def lost_gpu(x, design, arch, region, ckpt_held=True, include_partial=True, scram_only=False):
    """D2-d: $/yr of lost GPU time = dark hours x GPUs x $/GPU-h, plus per-event
    rollback (avoided when the checkpoint is held, Track C's product) and restart.
    scram_only: drop refuelling hours (architecture C's interim, audit 14 Oct 2026)."""
    rx = REACTORS[design]
    v = gpu_hour_value(x)
    dh = dark_hours(design, arch, region, x)
    ev_lo, ev_hi = rx["campus_dark_events"]
    events = 0.5 * (ev_lo + ev_hi)                     # scram events (refuelling is not an event here)
    if arch == "A":
        events *= dh / rx["islanded_dark_h"]          # the tie catches the rest
    if scram_only:
        dh *= rx["scram_dark_h"] / rx["islanded_dark_h"]
    rollback = 0.0 if ckpt_held else 0.5 * x["ckpt_interval"]
    per_event = (rollback + x["restart_h"]) * v
    load = CAMPUS["facility_mw"] * x["load_factor"]
    partial = partial_short(rx, load) > 0 and (arch == "island") and include_partial
    partial_cost = (rx["partial_h"] * (CAMPUS["gpus"] / CAMPUS["halls"]) * x["gpu_hour"]
                    if partial else 0.0)               # one hall shed through NuScale refuelling
    return dict(dark_h=dh, dark=dh * v, events=events, per_event=per_event,
                event_cost=events * per_event, partial=partial_cost,
                total=dh * v + events * per_event + partial_cost)


# ═══════════════════════════════════════════════════════════════════════════
#  D1-c  architecture C — what the island-first interim costs
# ═══════════════════════════════════════════════════════════════════════════
def interim(x, design, region, r=None):
    r = POLICY["discount"] if r is None else r
    m = x["interim_months"]
    L = capex(x, design, "C", region)
    defer_saving = L["grid_tie"] * (1 - (1 + r) ** (-m / 12.0))   # PV of paying the tie later
    # flows spread over the interim are discounted like the deferral (average PV factor)
    af = (1 - (1 + r) ** (-m / 12.0)) / (r * m / 12.0) if m > 0 else 1.0
    firm_saving = CAMPUS["facility_mw"] * 1e3 * x[f"firm_{region}"] * m / 12.0 * af
    # first refuelling falls 18-24 months after criticality (F1), so the interim
    # penalty is scram-driven only: no NuScale refuelling shortfall inside it
    # audit 14 Oct 2026: scram_only -- the single units' 465 h/yr includes 360 h of
    # refuelling, which this comment always said falls outside the interim
    lg_isl = lost_gpu(x, design, "island", region, include_partial=False, scram_only=True)
    # the comparator during the same months: architecture A on the service it
    # would actually have then — in PJM that is Interim NITS (non-firm, F-11 c = 0.9077)
    lg_A = lost_gpu(x, design, "A", "PJM_interim" if region == "PJM" else region, scram_only=True)
    avail_cost = (lg_isl["total"] - lg_A["total"]) * m / 12.0 * af
    return dict(months=m, tie_deferral_pv=defer_saving, firm_service_avoided=firm_saving,
                interim_lost_gpu=avail_cost,
                interim_dark_h=(lg_isl["dark_h"] - lg_A["dark_h"]) * m / 12.0,
                net_cost_of_C=avail_cost - defer_saving - firm_saving)


# ═══════════════════════════════════════════════════════════════════════════
#  D3  $/minute of ride-through
# ═══════════════════════════════════════════════════════════════════════════
# Track C inverter ladder (project, C2.4 / C3-relay / D0-b; held = GPU IT MW kept running).
# Audit 14 Oct 2026: 2 halls = 49.98 MW and 3 halls = 74.97 MW (2 x / 3 x 24.99).  C2.4's
# summary line said "57 MW" and "90 MW", which are its +57 / +89 mHz MARGINS, not megawatts.
LADDER = [
    dict(mw=212, held_gpu=0.0,  what="survives the transfer; holds no GPU load"),
    dict(mw=250, held_gpu=49.98, what="holds 2 halls; at the 58.7 MW checkpoint +1.8 mHz against +-24.8 ripple -- uncallable (A1.9, 15 Oct; was fails by 41 mHz)"),
    dict(mw=275, held_gpu=58.7, what="holds the 58.7 MW checkpoint +58.0 mHz vs +-22.0 ripple (D-1, A1.9 basis, 15 Oct: c2_4_sweep and g2_ladder agree; was +50.0 at 250 MW, +24.9 at the withdrawn 62.1 MW)"),
    dict(mw=300, held_gpu=58.7, what="checkpoint +79 mHz"),
    dict(mw=350, held_gpu=74.97, what="holds 3 halls"),
]
RECT = 1.0                         # RECTIFIER_EFF, A1.1: held_gpu is at the rack PDU.  14 Oct 2026: was
                                   # 0.945 = 199.9 / 211.4, a load-figure ratio, not an efficiency
NET_MW, COOL_CKPT_MW = 17.10, 14.0  # network 16.5 + 0.003 x 199.9 (Track A; was 17.13 at 211.4 MW GPU);
                                    # cooling during checkpoint (A1.5 phase 1)
DOD_ETA = 0.90 * 0.95              # usable fraction of nameplate MWh (assumed)
LATENCY_MW_PER_20MS = 140.0        # C2.4: each 20 ms of shed latency costs ~140 MW of inverter


def d3(x):
    pcs = x["pcs_gfl"] + x["gfm_premium"]           # $/kW
    rows = []
    for t in LADDER:
        held_fac = (t["held_gpu"] / RECT + NET_MW + COOL_CKPT_MW) if t["held_gpu"] else NET_MW
        mwh_per_min = held_fac / 60.0
        usd_per_min = mwh_per_min * 1e3 * x["dc_block"] / DOD_ETA
        rows.append(dict(**t, inverter_usd=t["mw"] * 1e3 * pcs, held_facility_mw=held_fac,
                         marginal_usd_per_min=usd_per_min,
                         minutes_on_installed=x["bess_mwh"] * DOD_ETA / held_fac * 60.0))
    latency_usd_per_ms = LATENCY_MW_PER_20MS / 20.0 * 1e3 * pcs
    # value side: rollback avoided per islanded campus-dark event by holding the checkpoint
    rollback_value = 0.5 * x["ckpt_interval"] * gpu_hour_value(x)
    return dict(ladder=rows, latency_usd_per_ms=latency_usd_per_ms,
                rollback_value_per_event=rollback_value)


# ═══════════════════════════════════════════════════════════════════════════
#  D2-c  operating-cost terms the model owes
# ═══════════════════════════════════════════════════════════════════════════
def t6_ageing(events_per_year):
    """T6 loss of life (IEC 60076-7 relative ageing, thermally non-upgraded paper,
    V = 2^((θh-98)/6)). Steady-state hot spot at K = 1.10 with ASSUMED ONAN
    distribution-transformer parameters (Δθor 60 K, R 5, x 0.8, H·gr 23 K, y 1.6,
    ambient 20 °C) — an UPPER BOUND, because a 1.8-min excursion never reaches the
    150-min top-oil steady state. 1.8 min above nameplate per S6 event (F_T6, arm B)."""
    K = 1.10
    top = 60.0 * ((1 + 5 * K * K) / 6.0) ** 0.8
    grad = 23.0 * K ** 1.6
    hs = 20 + top + grad
    V = 2 ** ((hs - 98.0) / 6.0)
    extra_h = events_per_year * 1.8 / 60.0 * (V - 1.0)
    # IEC 60076-7 normal insulation life ~180,000 h at V = 1 (review fix, 1 Oct:
    # the first version divided by 8,760 h and mislabelled a rate increase as life)
    return dict(hot_spot_c=hs, V=V, extra_equiv_h_per_yr=extra_h,
                ageing_rate_increase=extra_h / 8760.0,
                life_fraction_per_yr=(8760.0 + extra_h) / 180000.0,
                life_years=180000.0 / (8760.0 + extra_h))


# ═══════════════════════════════════════════════════════════════════════════
#  Range machinery
# ═══════════════════════════════════════════════════════════════════════════
_SAMPLES = None


def samples():
    """One shared sample set, so every Monte Carlo output in the file is drawn
    from the same 4,000 joint input draws and the results are mutually consistent."""
    global _SAMPLES
    if _SAMPLES is None:
        cols = {k: RNG.uniform(v["low"], v["high"], N_MC) for k, v in INPUTS.items()}
        _SAMPLES = [{k: float(cols[k][i]) for k in cols} for i in range(N_MC)]
    return _SAMPLES


def mc(fn):
    vals = np.array([fn(s) for s in samples()])
    return dict(p10=float(np.percentile(vals, 10)), p50=float(np.percentile(vals, 50)),
                p90=float(np.percentile(vals, 90)))


def ranged(fn):
    out = dict(stack_low=fn(point("low")), mid=fn(point("mid")), stack_high=fn(point("high")))
    out.update(mc(fn))
    return out


def tornado(fn, keys=None):
    base = fn(point("mid"))
    rows = []
    for k in (keys or INPUTS):
        lo = point("mid"); hi = point("mid")
        lo[k] = INPUTS[k]["low"]; hi[k] = INPUTS[k]["high"]
        a, b = fn(lo), fn(hi)
        if abs(b - a) > 1e-9 * max(1.0, abs(base)):
            rows.append(dict(input=k, low=a, high=b, swing=abs(b - a)))
    rows.sort(key=lambda r: -r["swing"])
    return base, rows


# ═══════════════════════════════════════════════════════════════════════════
#  Run everything
# ═══════════════════════════════════════════════════════════════════════════
def main():
    res = dict(campus=CAMPUS, policy=POLICY, inputs=INPUTS, reactors=REACTORS)
    designs = list(REACTORS)

    # D1-b CAPEX
    D1 = {}
    for d in designs:
        for region in ("ERCOT", "PJM"):
            key = f"{d}|A|{region}"
            tot = lambda x, d=d, region=region: sum(capex(x, d, "A", region).values())
            items_mid = capex(point("mid"), d, "A", region)
            rr = ranged(tot)
            D1[key] = dict(items_mid=items_mid, total=rr,
                           per_unit_mid=per_unit(rr["mid"]),
                           per_unit_p10=per_unit(rr["p10"]), per_unit_p90=per_unit(rr["p90"]))
    res["D1b_capex"] = D1
    # IT reference (not part of the facility CAPEX)
    res["it_reference"] = dict(gb200=(1408 * 2.8e6, 1408 * 3.4e6), gb300=(1408 * 5.0e6, 1408 * 6.5e6))

    # D1-c interim (architecture C)
    res["D1c_interim"] = {f"{d}|{rg}": {k: ranged(lambda x, d=d, rg=rg, k=k: interim(x, d, rg)[k])
                                          for k in ("tie_deferral_pv", "firm_service_avoided",
                                                    "interim_lost_gpu", "interim_dark_h", "net_cost_of_C")}
                          for d in designs for rg in ("ERCOT", "PJM")}
    # the F1 point: NuScale / PJM, 10 months, at the D-3 base price
    x10 = point("mid"); x10["interim_months"] = 10; x10["gpu_hour"] = 2.25
    res["D1c_F1_point"] = {d: interim(x10, d, "PJM") for d in designs}

    # D1-d tornado on total CAPEX (NuScale, A, ERCOT — the reference configuration)
    base, rows = tornado(lambda x: sum(capex(x, "NuScale", "A", "ERCOT").values()))
    res["D1d_tornado_capex"] = dict(base=base, rows=rows[:12])
    # and on the all-in energy cost $/MWh (adds the operating inputs)
    def allin(x, d="NuScale", region="ERCOT"):
        A, _, mwh = annual(x, d, "A", region)
        return (sum(A.values()) + lost_gpu(x, d, "A", region)["total"]) / mwh
    b2, rows2 = tornado(allin)
    res["D1d_tornado_allin"] = dict(base=b2, rows=rows2[:12])

    # D2-a LCOE
    res["D2a_lcoe"] = {}
    for d in designs:
        out = {}
        for basis in ("nameplate", "delivered", "headroom_ratio"):
            out[basis] = ranged(lambda x, d=d, b=basis: lcoe(x, d)[b])
        out["delivered_at_6pct"] = ranged(lambda x, d=d: lcoe(x, d, r=0.06)["delivered"])
        out["delivered_at_10pct"] = ranged(lambda x, d=d: lcoe(x, d, r=0.10)["delivered"])
        res["D2a_lcoe"][d] = out

    # D2 all-in campus energy cost $/MWh, architecture A, both regions (+ lost GPU time)
    res["D2_allin"] = {}
    for d in designs:
        for region in ("ERCOT", "PJM"):
            def f_energy(x, d=d, region=region):
                A, _, mwh = annual(x, d, "A", region)
                return sum(A.values()) / mwh
            def f_gpu(x, d=d, region=region):
                _, _, mwh = annual(x, d, "A", region)
                return lost_gpu(x, d, "A", region)["total"] / mwh
            A_mid, _, mwh = annual(point("mid"), d, "A", region)
            res["D2_allin"][f"{d}|{region}"] = dict(
                energy_cost=ranged(f_energy), lost_gpu_per_mwh=ranged(f_gpu),
                items_mid_per_mwh={k: v / mwh for k, v in A_mid.items()})
    # single-unit islanded with gas backup vs without (D-3's 'gas pays' check)
    res["D2_gas_option"] = {}
    for d in ("BWRX-300", "Natrium"):
        def no_gas(x, d=d):
            return lost_gpu(x, d, "island", "ERCOT")["dark"]
        def gas(x, d=d):
            A, _, _ = annual(x, d, "island", "ERCOT", gas_mw=CAMPUS["facility_mw"])   # was 250.0
            return A["gas_capital"] + A["gas_fom"] + A["gas_fuel"]
        res["D2_gas_option"][d] = dict(dark_hours_cost=ranged(no_gas), gas_annual=ranged(gas))

    # D2-c operating terms
    res["D2c_t6"] = {lbl: t6_ageing(n) for lbl, n in
                     (("weekly", 52), ("daily", 365), ("hourly", 8760))}
    res["D2c_bess_fade"] = ranged(lambda x: x["fade"] * x["bess_mwh"] * 1e3 * x["dc_block"])

    # D2-d lost GPU time per architecture and reactor
    res["D2d_lost_gpu"] = {}
    for d in designs:
        for arch in ("A", "island"):
            for held in (True, False):
                res["D2d_lost_gpu"][f"{d}|{arch}|ckpt_{'held' if held else 'lost'}"] = \
                    ranged(lambda x, d=d, arch=arch, held=held: lost_gpu(x, d, arch, "ERCOT", held)["total"])

    # D3
    res["D3"] = dict(mid=d3(point("mid")), low=d3(point("low")), high=d3(point("high")))

    json.dump(res, open(os.path.join(HERE, "trackd_results.json"), "w"), indent=1, default=float)
    return res


if __name__ == "__main__":
    r = main()
    print("written trackd_results.json")
