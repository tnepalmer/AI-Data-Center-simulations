#!/usr/bin/env python3
"""
a24_ups_topology.py — A2.4 UPS topology, LV plane, and what Track C backs up.

WHAT A2.4 OWES
--------------
  item 4  RECTIFIER_EFF plane: 415 VAC / 480 VAC / 800 VDC
  item 5  power-shelf redundancy, unresolved across vendor documents
  + A2.3's 65 kA vs 85 kA AIC argument
  + A2.2's 96 vs 80 transformer count
  + the question this task exists for: WHAT IS TRACK C'S STORAGE BACKING UP?

THE FRAMING THAT MAKES THIS TRACTABLE
-------------------------------------
The three candidate topologies are NOT substitutes on the same time axis:

    in-rack capacitance   ~35 ms      a transient SMOOTHER (NVIDIA never
                                      claims ride-through for it)
    rack BBU              240 s       a SOURCE-TRANSFER bridge (OCP ORv3
                                      spec §4, verbatim)
    BESS                  hours       an ENERGY asset; UPS-grade sub-cycle
                                      behaviour is at demonstration stage

So the real question is not "which one" but "what has to be covered between
35 ms and the point the island is carrying load", and who covers it.

AND THE THING THAT MAKES THIS CAMPUS DIFFERENT
----------------------------------------------
A conventional data centre sizes its UPS to bridge utility loss to GENERATOR
START — tens of seconds.  Here there is no generator start: the SMR is already
running and synchronised, and decision A4-a makes grid-parallel-with-islanding
the normal state.  The bridge requirement collapses from minutes to the
fault-clearing and transfer window, which standards put at ~0.5-1 s.

Author: Track A / A2.4   Date: 2026-09-09
"""
import math

# ── Rack, from A1.1 ──────────────────────────────────────────────────────────
RACK_KW = 142.0            # GB300 NVL72 at the PDU
RACK_PEAK_KW = 155.0       # HPE QuickSpecs GB300 peak
GPUS_PER_RACK = 72
SHELVES = 8
SHELF_KW = 33.0            # NVIDIA reference architecture
J_PER_GPU = 65.0           # NVIDIA GB300 blog, "Measured benefits and results"

# ── Campus, from A1 / A2.2 ───────────────────────────────────────────────────
IT_MW = 216.4              # GPU 199.9 + network 16.5
CAMPUS_MW = 241.9
N_RACKS = 1408

# ── OCP Open Rack V3 BBU Shelf Spec Rev 1.1 ─────────────────────────────────
OCP_BBU_KW_NOM = 18.0      # §5.1
OCP_BBU_KW_PEAK = 27.0     # §5.1
OCP_BBU_S = 240.0          # §5.1, at 15 kW
OCP_BBU_KWH = 15.0 * OCP_BBU_S / 3600.0   # 1.00 kWh usable
OCP_BBU_OU = 2

# ── Ride-through requirements ────────────────────────────────────────────────
# ITIC (CBEMA) Curve Application Note, rev 2000 — the IT-equipment envelope
ITIC = [("0 V dropout", 0.020), ("sag to 70 %", 0.5), ("sag to 80 %", 10.0)]
# ERCOT NOGRR282 Large Electronic Load, via A4.1
ERCOT = [("0.50-0.80 pu", 0.5), ("0.80-0.90 pu", 2.0)]

# ── UPS efficiency, Vertiv / Eaton / Schneider ──────────────────────────────
UPS_MODES = [("double conversion VFI", 0.970),
             ("dynamic online", 0.983),
             ("line-interactive VI", 0.990),
             ("eco / VFD", 0.995)]
ENERGY_USD_MWH = 60.0      # A1.9 blended energy cost

# ── LV plane inputs, from A2.1 / A2.2 / A2.3 ────────────────────────────────
MV_KV = 34.5               # A2.1 decision — 13.8 kV rejected on fault duty
MV_KA = 38.4               # A2.3 bus-4 duty
PCT_Z = 0.065              # A2.2 assumption, band 6.0-7.5 %
TOL = 0.075                # ANSI C57.12.00 nameplate impedance tolerance
LV_CEILING_A = 5000.0      # LV section ampacity ceiling, A2.2
HALL_MVA = 30.09           # A2.2 hall block with peaking
N_HALLS = 8
PODS_PER_HALL = 22
AIC_TIERS = [42.0, 65.0, 85.0, 100.0, 200.0]   # standard LV switchgear classes
XFMR_USD_K = (250.0, 350.0)    # installed cost per unit substation, estimate
AIC_UPLIFT_K = (20.0, 35.0)    # 65 -> 85 kA uplift per LV line-up, estimate
RECT_EFF_DC = 0.985        # 800 VDC plane, modelled rectifier efficiency
BUS8_SAG_PU = 0.863        # A2.3, bus 8 during a bus-6 fault
UV_TRIP_PU = 0.70          # v12 UV_TRIP_V_PU


def h1(t):
    print("\n" + "-" * 92); print(f"  {t}"); print("-" * 92)


def main():
    print("=" * 92)
    print("A2.4  UPS TOPOLOGY, LV PLANE, AND WHAT TRACK C IS BACKING UP")
    print("=" * 92)

    # ── item 5 ──────────────────────────────────────────────────────────────
    h1("ITEM 5 — power-shelf redundancy.  The vendor documents do NOT conflict.")
    installed = SHELVES * SHELF_KW
    n_nom = RACK_KW / SHELF_KW
    n_pk = RACK_PEAK_KW / SHELF_KW
    print(f"  NVIDIA reference architecture: {SHELVES} shelves x {SHELF_KW:.0f} kW "
          f"= {installed:.0f} kW installed")
    print(f"  Rack draw: {RACK_KW:.0f} kW nominal, {RACK_PEAK_KW:.0f} kW peak "
          f"(HPE QuickSpecs)")
    print(f"  Shelves needed: {n_nom:.2f} -> {math.ceil(n_nom)} at nominal, "
          f"{n_pk:.2f} -> {math.ceil(n_pk)} at peak")
    print(f"  Installed / draw = {installed/RACK_KW:.2f}x")
    print()
    for w in (4, 5, 6):
        cap = w * SHELF_KW
        ok_n = "OK " if cap >= RACK_KW else "NO "
        ok_p = "OK " if cap >= RACK_PEAK_KW else "NO "
        print(f"    {w}+{SHELVES-w}:  {cap:6.0f} kW working   "
              f"vs {RACK_KW:.0f} kW nominal {ok_n}  "
              f"vs {RACK_PEAK_KW:.0f} kW peak {ok_p}")
    print(f"\n  ** 4+4 is ARITHMETICALLY IMPOSSIBLE for GB300 ** — 132 kW of")
    print(f"  working capacity cannot carry a {RACK_KW:.0f} kW rack.  So the")
    print(f"  Supermicro '8 shelves = 132 kW' figure is NOT a shelf-capacity")
    print(f"  statement for this rack.  132 kW is the published GB200 NVL72")
    print(f"  rack rating (HPE QuickSpecs).  The two documents describe")
    print(f"  DIFFERENT RACKS and were never in conflict.")
    print(f"\n  RESOLVED: {math.ceil(n_pk)} working + {SHELVES-math.ceil(n_pk)} "
          f"redundant = N+{SHELVES-math.ceil(n_pk)} at the shelf level,")
    print(f"  sized on the {RACK_PEAK_KW:.0f} kW peak.  The rack survives loss of "
          f"{SHELVES-math.ceil(n_pk)} of {SHELVES} shelves.")
    print(f"  That is BETTER than 2N, and it means rack-level power redundancy")
    print(f"  is ALREADY SOLVED — no UPS is needed for shelf failure, only for")
    print(f"  UPSTREAM events.")

    # ── the time axis ───────────────────────────────────────────────────────
    h1("THE TIME AXIS — what each candidate actually covers")
    e_rack_j = J_PER_GPU * GPUS_PER_RACK
    print(f"  In-rack capacitance: {J_PER_GPU:.0f} J/GPU x {GPUS_PER_RACK} = "
          f"{e_rack_j:.0f} J = {e_rack_j/1000:.2f} kJ per rack")
    for kw, lab in ((RACK_KW, "nominal"), (RACK_PEAK_KW, "peak")):
        print(f"     at {kw:.0f} kW ({lab}): {e_rack_j/(kw*1000)*1000:.1f} ms "
              f"= {e_rack_j/(kw*1000)*60:.1f} cycles at 60 Hz")
    print("  NVIDIA describes these as SMOOTHING capacitors and claims no")
    print("  ride-through duration.  Treat ~35 ms as a derived bound, not a spec.")
    print()
    print(f"  OCP ORv3 BBU shelf: {OCP_BBU_KW_NOM:.0f} kW nominal / "
          f"{OCP_BBU_KW_PEAK:.0f} kW peak, {OCP_BBU_S:.0f} s at 15 kW "
          f"= {OCP_BBU_KWH:.2f} kWh usable")
    n_bbu = math.ceil(RACK_KW / OCP_BBU_KW_NOM)
    print(f"     to carry a {RACK_KW:.0f} kW rack needs {n_bbu} shelves "
          f"({n_bbu*OCP_BBU_OU} OU of a ~44 OU rack = "
          f"{n_bbu*OCP_BBU_OU/44*100:.0f} % of the rack)")
    print(f"     duration that buys: "
          f"{n_bbu*OCP_BBU_KWH*3600/RACK_KW:.0f} s — vastly more than needed")
    print("     ** The ORv3 BBU is POWER-limited, not energy-limited, at this")
    print("     density.  It was designed for 15-18 kW racks. **")

    # ── the requirement ─────────────────────────────────────────────────────
    h1("THE REQUIREMENT — and why it is ~1 s here, not minutes")
    print("  ITIC (CBEMA) rev 2000, the IT-equipment envelope:")
    for lab, s in ITIC:
        print(f"     {lab:<16} {s*1000:>8.0f} ms")
    print("  ERCOT NOGRR282 Large Electronic Load (A4.1), binding at >= 75 MW:")
    for lab, s in ERCOT:
        print(f"     {lab:<16} {s*1000:>8.0f} ms")
    need_s = 1.0
    print(f"\n  Binding case: ERCOT 0.5 s at 0.50-0.80 pu.  Design to {need_s:.0f} s.")
    print("  There is NO generator start to bridge — the SMR is already running")
    print("  and synchronised (decision A4-a).  The classic 240 s BBU and the")
    print("  5-30 min centralised UPS are both sized for a problem this campus")
    print("  does not have.")
    e_mwh = IT_MW * need_s / 3600.0
    print(f"\n  Energy to hold the whole IT tier for {need_s:.0f} s: "
          f"{IT_MW:.1f} MW x {need_s:.0f} s = {e_mwh*1000:.1f} kWh")
    print(f"  For scale, the Track C slow fleet is ~200 MWh — this is "
          f"{e_mwh/200*100:.3f} % of it.")
    print("  ** The requirement is trivial in ENERGY and entirely about WHERE")
    print("  the energy sits and whether it can ISOLATE the load. **")

    # ── centralised UPS cost ────────────────────────────────────────────────
    h1("OPTION B — centralised UPS: what the series stage costs")
    print(f"  {'mode':<26}{'eff':>7}{'loss MW':>10}{'GWh/yr':>10}"
          f"{'$M/yr':>9}{'heat MW':>10}")
    for lab, eff in UPS_MODES:
        loss = IT_MW * (1 / eff - 1)
        print(f"  {lab:<26}{eff*100:>6.1f}%{loss:>10.2f}"
              f"{loss*8.760:>10.1f}{loss*8760*ENERGY_USD_MWH/1e6:>9.2f}{loss:>10.2f}")
    print("\n  The VFI-to-eco delta is ~5 MW and ~$2.6 M/yr — real, but not")
    print("  architecture-deciding.  The stronger objection is that every watt")
    print("  of that loss is ALSO heat the A1.3 cooling plant must reject, and")
    print("  that a series stage at 250 MW must itself be N+1.")

    # ── series vs parallel ──────────────────────────────────────────────────
    h1("OPTION C — BESS as UPS.  The objection is TOPOLOGICAL, not temporal.")
    print("  The usual argument against a BESS-as-UPS is 'too slow'.  That is the")
    print("  WEAK argument, and a reviewer will break it: grid-forming inverters")
    print("  respond in 1-2 ms and IEEE 2800-2022 defines the class.")
    print()
    print("  The argument that holds is SERIES vs PARALLEL:")
    print("     a UPS is IN SERIES with the load.  It DECOUPLES the load from the")
    print("        upstream bus.  Whatever happens upstream, the load sees the")
    print("        inverter output.  IEC 62040-3 VFI classifies exactly this.")
    print("     a BESS is IN PARALLEL at bus 5.  It can only SUPPORT bus voltage.")
    print("        For a fault between bus 5 and the rack, the BESS is on the")
    print("        wrong side of the fault and contributes fault current, not")
    print("        ride-through.")
    print()
    print("  ** No standard certifies 'BESS replaces UPS'.  IEEE 1547 and 2800")
    print("  protect the GRID from the DER; they say nothing about protecting a")
    print("  LOAD from the grid.  That is IEC 62040-3 territory, and no BESS")
    print("  product is listed to it. **")

    # ── item 4: LV plane, computed ──────────────────────────────────────────
    h1("ITEM 4 — the LV plane.  Fault duty computed, not asserted.")
    mva_sc = math.sqrt(3) * MV_KV * MV_KA          # A2.3 bus-4 duty
    print(f"  MV source, from A2.3: {MV_KA:.1f} kA at {MV_KV:.1f} kV "
          f"= {mva_sc:.0f} MVA short-circuit at bus 4")
    print(f"  Transformer %Z {PCT_Z*100:.1f} % nominal, ANSI C57.12.00 tolerance "
          f"+/-{TOL*100:.1f} % -> worst case {PCT_Z*(1-TOL)*100:.2f} %")
    print("  Motor contribution at the IT unit substations is taken as ZERO: the")
    print("  connected load is rack PSUs, which are non-regenerative.  Cooling")
    print("  unit substations are a separate case and are NOT covered here.")
    print()
    print(f"  {'plane':<9}{'kVA':>7}{'LV A':>8}{'Isc nom':>10}{'Isc worst':>11}"
          f"{'AIC tier':>10}{'units':>7}{'pods/unit':>11}")
    lv_rows = []
    for volt, kva in ((415.0, 3000.0), (480.0, 3000.0), (480.0, 3750.0)):
        i_fl = kva * 1e3 / (math.sqrt(3) * volt)
        z_src = kva / 1e3 / mva_sc
        i_nom = i_fl / (z_src + PCT_Z) / 1e3
        i_wc = i_fl / (z_src + PCT_Z * (1 - TOL)) / 1e3
        tier = next(t for t in AIC_TIERS if t >= i_wc)
        work = math.ceil(HALL_MVA / kva * 1e3)
        units = (work + 1) * N_HALLS
        fits = i_fl <= LV_CEILING_A
        lv_rows.append((volt, kva, i_fl, i_nom, i_wc, tier, units, fits))
        print(f"  {volt:<9.0f}{kva:>7.0f}{i_fl:>8.0f}{i_nom:>10.1f}{i_wc:>11.1f}"
              f"{tier:>10.0f}{units:>7d}{PODS_PER_HALL/work:>11.2f}"
              f"   {'' if fits else '<-- EXCEEDS %d A LV SECTION' % LV_CEILING_A}")
    print(f"\n  ** 480 V buys EITHER the cheaper breaker class OR the smaller unit")
    print(f"  count -- not both. **  At 3000 kVA the worst-case duty drops from")
    print(f"  {lv_rows[0][4]:.1f} kA to {lv_rows[1][4]:.1f} kA and clears the 65 kA tier; at 3750 kVA it")
    print(f"  rises to {lv_rows[2][4]:.1f} kA and needs 85 kA again.  A2.2 assumed the 80-unit")
    print(f"  option came free.  It does not.")
    print(f"\n  And 3750 kVA gives {PODS_PER_HALL/math.ceil(HALL_MVA/3.75):.2f} pods per transformer -- the same")
    print(f"  rounding artefact A2.2 rejected 2500 kVA for.")

    # cost of the two 480 V variants
    print()
    d_units = lv_rows[1][6] - lv_rows[2][6]
    print(f"  Rough trade: {d_units} fewer unit substations at "
          f"${XFMR_USD_K[0]:.0f}-{XFMR_USD_K[1]:.0f} k installed = "
          f"${d_units*XFMR_USD_K[0]/1e3:.1f}-{d_units*XFMR_USD_K[1]/1e3:.1f} M saved,")
    print(f"  against a 65->85 kA uplift on {lv_rows[2][6]} line-ups at "
          f"${AIC_UPLIFT_K[0]:.0f}-{AIC_UPLIFT_K[1]:.0f} k = "
          f"${lv_rows[2][6]*AIC_UPLIFT_K[0]/1e3:.1f}-"
          f"{lv_rows[2][6]*AIC_UPLIFT_K[1]/1e3:.1f} M.")
    print("  CAPEX favours 3750 kVA.  It is rejected anyway -- see below.")

    # ── 800 VDC ─────────────────────────────────────────────────────────────
    h1("ITEM 4 continued — 800 VDC, and a claim that needs correcting")
    print("  ** NVIDIA's two 800 VDC numbers have DIFFERENT baselines. **")
    print("     'up to 5 % end-to-end efficiency'  is vs in-rack 54 VDC busbar")
    print("     '45 % less copper'                 is vs 415 VAC")
    print("  Quoting them as one claim against one architecture is a misreading,")
    print("  and it is the kind of thing a reviewer catches.")
    print()
    print("  Readiness FOR : NVIDIA Kyber production 2027; OCP Diablo 400")
    print("                  (+/-400 VDC, Meta + Microsoft + Google); MV-input")
    print("                  rectifiers exist at 3.5 MW.")
    print("  Readiness AGAINST: ORNL (arXiv 2606.25095) documents demonstrated")
    print("                  solid-state transformers only at 6.6-13.2 kV and")
    print("                  0.35-1 MW -- two orders below a 3 MW unit sub.")
    print("                  No DC-side arc-flash method in IEEE 1584-2018.")
    print("                  No listed 800 VDC LV protective device class.")
    print(f"  Effect if adopted: RECTIFIER_EFF {RECT_EFF_DC:.3f} vs 1.000, i.e.")
    print(f"  a modelled saving of {IT_MW*(1-RECT_EFF_DC):.2f} MW -- inside the")
    print("  uncertainty of the loss model itself.  NOT a freeze-gate input.")

    # ── the transfer that never happens ─────────────────────────────────────
    h1("THE RESOLUTION — this campus never performs a source transfer")
    print("  Every UPS sizing argument above assumes the load's SOURCE CHANGES.")
    print("  Under decision A4-a it does not:")
    print("     normal state   grid-parallel, SMR synchronised and carrying load")
    print("     islanding      the GRID-TIE BREAKER OPENS.  The SMR does not")
    print("                    start, transfer, or pick up -- it was already there.")
    print("  The load's source is CONTINUOUS through the event.  What the racks")
    print("  see is a frequency and voltage TRANSIENT, not an interruption.")
    print()
    print("  That transient is exactly what A4 measures in ANDES.  So the UPS")
    print("  question for this campus is a RIDE-THROUGH question already inside")
    print("  the existing model -- not a stored-energy sizing question.")
    print()
    print(f"  A2.3 measured bus 8 at {BUS8_SAG_PU:.3f} pu during a bus-6 fault.")
    print("  Against the envelopes:")
    print(f"     ITIC   shallowest sag limit is 'to 80 % for 10 s'.  "
          f"{BUS8_SAG_PU:.3f} pu is")
    print(f"            ABOVE 0.80 pu, so the event is in ITIC's "
          f"NO-INTERRUPTION region for any duration.")
    print(f"     ERCOT  the 0.5 s obligation applies over 0.50-0.80 pu.  "
          f"{BUS8_SAG_PU:.3f} pu is")
    print(f"            above that band -- continuous operation is required and "
          f"is achievable.")
    print(f"     UV trip setting {UV_TRIP_PU:.2f} pu -> margin "
          f"{BUS8_SAG_PU-UV_TRIP_PU:+.3f} pu")
    print("\n  The residual case is a fault on a hall's OWN MV bus or LV bus.")
    print("  There, any campus-level UPS or BESS is on the wrong side of the")
    print("  fault.  That hall is lost -- 24.99 MW, 12.5 % of campus -- and the")
    print("  fix is fault isolation and one-line topology (A2.6), not storage.")

    # ── what Track C backs up ───────────────────────────────────────────────
    h1("WHAT TRACK C'S STORAGE IS ACTUALLY BACKING UP")
    print("  NOT the IT load.  Track C's BESS sits in PARALLEL at bus 5 and")
    print("  cannot decouple anything.  What it backs up is the ISLAND ITSELF:")
    print("     1. frequency response -- arresting ROCOF and the UFLS-S1 margin.")
    print("        A4.5 showed this is a BANDWIDTH problem: utilisation is only")
    print("        20-26 %, and retuning beat adding MW by ~13x.")
    print("     2. SMR load-following -- absorbing the AI swing (A4.1: 37.5 % of")
    print("        GPU load in 2 s on training) that the reactor cannot follow.")
    print("     3. voltage support at bus 5 and reactive margin.")
    print("     4. energy through an SMR forced outage or refuelling, IF Track C")
    print("        is sized for it -- a separate decision, not this one.")
    print("  ** Track C should be sized on ROCOF, swing rate and controller")
    print("  bandwidth.  It should NOT carry a UPS autonomy requirement, and any")
    print("  sizing that does is sizing for a duty this architecture does not")
    print("  impose. **")

    # ── decision ────────────────────────────────────────────────────────────
    h1("DECISION")
    print("  A2.4-a  LV plane: 480 VAC, 3000 kVA unit substations, 96 campus-wide.")
    print("          - clears the 65 kA AIC tier at worst-case %Z "
          f"({lv_rows[1][4]:.1f} kA)")
    print("          - keeps A2.2's 2-pods-per-transformer mapping")
    print("          - LV secondary "
          f"{lv_rows[1][2]:.0f} A vs the {LV_CEILING_A:.0f} A section ceiling")
    print("          - RECTIFIER_EFF stays 1.000; item 4 CLOSED for the freeze")
    print("          - 3750 kVA/80 units is cheaper but reintroduces both the")
    print("            85 kA class and the pod rounding artefact")
    print()
    print("  A2.4-b  No centralised UPS.  No rack BBU.  Ride-through only.")
    print("          - the campus performs no source transfer (A4-a)")
    print("          - in-rack capacitance covers the "
          f"{J_PER_GPU*GPUS_PER_RACK/(RACK_KW*1000)*1000:.0f} ms notch")
    print("          - a 216 MW series stage would cost "
          f"{IT_MW*(1/UPS_MODES[0][1]-1):.1f} MW of loss and heat")
    print("          - ORv3 BBU is power-limited: "
          f"{math.ceil(RACK_KW/OCP_BBU_KW_NOM)*OCP_BBU_OU} OU of a 44 OU rack")
    print()
    print("  A2.4-c  Item 5 CLOSED: 5 working + 3 redundant power shelves (N+3).")
    print("          The Supermicro/NVIDIA conflict was a GB200-vs-GB300 mixup.")
    print()
    print("  RISK CHECKED AND CLOSED: the 33 kW ORv3 HPR shelf is dual-rated.")
    print("     Advanced Energy 33 kW ORv3 HPR datasheet: '346 to 480 VAC 3 phase")
    print("        5 wire Wye', absolute limit 0-528 V")
    print("     Vertiv PowerDirect Rack 33 kW: 'accepts 400/230 to 480/277 VAC'")
    print("     Lenovo GB300 NVL72 product guide: 'Wide input voltage range of")
    print("        200-277VAC (346-480 VAC WYE 5 wires)'")
    print("  415 V is MID-RANGE, not the ceiling, and no source ties output")
    print("  rating to input voltage.  Caveat: NVIDIA, HPE and Supermicro are all")
    print("  SILENT on shelf input voltage, and the OCP base spec was")
    print("  unreachable, so this rests on component vendor datasheets plus one")
    print("  integrator rack document -- not a first-party NVIDIA statement.")
    print()
    print("  BONUS for A2.5 -- 480 V also cuts the rack whip current:")
    for v in (415.0, 480.0):
        print(f"     {v:.0f} V: shelf {SHELF_KW*1e3/(math.sqrt(3)*v):.1f} A/phase, "
              f"rack at {RACK_KW:.0f} kW {RACK_KW*1e3/(math.sqrt(3)*v):.0f} A, "
              f"at {RACK_PEAK_KW:.0f} kW peak "
              f"{RACK_PEAK_KW*1e3/(math.sqrt(3)*v):.0f} A")
    print(f"     -> {(1-415/480)*100:.0f} % less busway and whip copper for the "
          f"same kW.  A2.5 owns the sizing.")

    print("\n" + "=" * 92)


if __name__ == "__main__":
    main()
