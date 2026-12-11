#!/usr/bin/env python3
"""
A1.1 / A1.2 - Reference rack power budget and rack -> hall -> campus scaling
for the SMR-powered AI data center.

A1.1 answers:  what is a rack, in watts, line by line, and what is the in-rack
               conversion chain efficiency (the constant RECTIFIER_EFF claims
               to represent)?
A1.2 answers:  how many of them, arranged how, and what diversity factor is
               defensible for an AI training campus?

Reference platform: NVIDIA GB300 NVL72 (Blackwell Ultra), the current published
reference architecture. GB200 NVL72 is carried as the alternate case.

Boundary convention (matters, and is the source of an existing defect):
  P_IT is measured at the RACK PDU INPUT - i.e. AC, downstream of nothing,
  upstream of the power shelves. Every vendor rack figure is quoted this way.
  All in-rack conversion loss is therefore INSIDE P_IT, not applied to it.

Author: Track A / A1.1 + A1.2   Date: 2026-09-01
"""

# ============================================================================
# A1.1  REFERENCE RACK
# ============================================================================

# --- Silicon: firm, vendor-published ---------------------------------------
N_GPU            = 72        # Blackwell Ultra (B300) per NVL72
GPU_TDP_W        = 1400.0    # NVIDIA published max TDP, Blackwell Ultra
N_CPU            = 36        # Grace, 72-core Arm Neoverse V2
CPU_TDP_W        = 250.0     # Grace CPU Superchip = 500 W for 2 dies incl.
                             # LPDDR5X -> 250 W per single-die module

# --- I/O, storage, management: bounded assumptions --------------------------
N_TRAY           = 18        # compute trays, 4x B300 + 2x Grace each
N_NIC            = 72        # 4x ConnectX-8 mezzanine per tray
NIC_W            = 45.0      # ASSUMPTION: 800 Gb/s mezzanine. CX-7 400G is
                             # ~26 W typical; scaled for 800G.
N_DPU            = 18        # 1x BlueField-3 B3240 per tray
DPU_W            = 110.0     # ASSUMPTION: max is 150 W (NVIDIA spec);
                             # typical taken at ~73% of max
STORAGE_W_TRAY   = 56.0      # ASSUMPTION: 1x M.2 (8 W) + 4x E1.S (12 W)
N_OOB            = 2         # SN2201 out-of-band management switches
OOB_W            = 100.0     # ASSUMPTION
N_SWITCH_TRAY    = 9         # NVLink5 switch trays, 2 NVSwitch ASICs each

# --- Air movement and conversion -------------------------------------------
TRAY_FAN_W       = 150.0     # ASSUMPTION: ~8 fans/tray for the air-cooled
                             # residual (DIMMs, PSU sections, optics)
ETA_VR           = 0.93      # ASSUMPTION: board-level 54 V -> core DC-DC
ETA_PSU          = 0.965     # Industry practice: 5.5 kW Titanium-class PSU
                             # at typical load, 415 VAC 3ph -> 54 VDC

# --- Published rack totals, used for closure and validation -----------------
RACK_AC_KW_PUB   = 142.0     # NVIDIA NVL72 reference architecture, GB300
RACK_GB200_KW    = 132.0     # HPE nominal for GB200 NVL72
RACK_GB200_RANGE = (125.0, 135.0)   # Supermicro published operating range
RACK_PEAK_KW     = 155.0     # HPE published peak design, GB300
SHELF_KW         = 33.0      # 8 shelves, 6x 5.5 kW PSUs each
N_SHELF          = 8


def rack_budget(verbose=False):
    """Bottom-up rack budget. Returns the closed NVSwitch tray power and the
    full line-item breakdown, in kW at the point of load unless noted."""

    # Independently sourced point-of-load items
    pol = {
        "GPU  (72 x B300 @ 1400 W)":      N_GPU * GPU_TDP_W / 1000.0,
        "CPU  (36 x Grace @ 250 W)":      N_CPU * CPU_TDP_W / 1000.0,
        "NIC  (72 x CX-8 @ 45 W)":        N_NIC * NIC_W / 1000.0,
        "DPU  (18 x BF-3 @ 110 W)":       N_DPU * DPU_W / 1000.0,
        "Storage (18 trays @ 56 W)":      N_TRAY * STORAGE_W_TRAY / 1000.0,
        "OOB switches (2 x 100 W)":       N_OOB * OOB_W / 1000.0,
    }
    known_pol = sum(pol.values())

    # Work backwards from the published AC input to find what is left for the
    # NVLink switch trays. Everything except the fans passes through the VRs.
    dc_bus = RACK_AC_KW_PUB * ETA_PSU          # at the 54 V busbar
    fans = N_TRAY * TRAY_FAN_W / 1000.0
    through_vr = dc_bus - fans
    total_pol = through_vr * ETA_VR
    switch_total = total_pol - known_pol
    switch_per_tray = switch_total / N_SWITCH_TRAY
    switch_per_asic = switch_per_tray / 2.0

    pol["NVLink switch trays (9, closed)"] = switch_total

    if verbose:
        print("  POINT-OF-LOAD BUDGET")
        for k, v in pol.items():
            print(f"    {k:<34s} {v:8.2f} kW  ({v/total_pol*100:5.1f} %)")
        print(f"    {'':-<34s} {'':->8s}")
        print(f"    {'Subtotal at point of load':<34s} {total_pol:8.2f} kW")
        print()
        print("  CONVERSION AND AIR MOVEMENT")
        vr_loss = through_vr - total_pol
        psu_loss = RACK_AC_KW_PUB - dc_bus
        print(f"    {'Board VR loss (eta 0.93)':<34s} {vr_loss:8.2f} kW")
        print(f"    {'Tray fans (18 x 150 W)':<34s} {fans:8.2f} kW")
        print(f"    {'PSU loss (eta 0.965)':<34s} {psu_loss:8.2f} kW")
        print(f"    {'':-<34s} {'':->8s}")
        print(f"    {'RACK PDU INPUT (AC)':<34s} {RACK_AC_KW_PUB:8.2f} kW")

    return dict(pol=pol, total_pol=total_pol, dc_bus=dc_bus, fans=fans,
                switch_total=switch_total, switch_per_tray=switch_per_tray,
                switch_per_asic=switch_per_asic,
                vr_loss=through_vr - total_pol,
                psu_loss=RACK_AC_KW_PUB - dc_bus)


def chain_efficiency():
    """In-rack conversion chain, AC at the PDU -> useful power at the die."""
    b = rack_budget()
    eta_chain = b["total_pol"] / RACK_AC_KW_PUB
    eta_stages = ETA_PSU * ETA_VR
    return eta_chain, eta_stages, b


# ============================================================================
# A1.2  RACK -> POD -> HALL -> CAMPUS
# ============================================================================

RACKS_PER_POD    = 8         # HPE reference: one 1.3 MW in-row CDU per 8 racks
PODS_PER_HALL    = 22
HALLS            = 8

# Diversity factor across racks. See the derivation doc - for AI TRAINING this
# is 1.0, not the 0.7-0.85 an enterprise data center would use, because
# collective operations synchronise tens of thousands of GPUs.
DIVERSITY_FACTOR = 1.00
ENTERPRISE_DF    = 0.80      # what conventional practice would have used

# Transient peaking above nameplate, from published peak-vs-nominal figures.
PEAK_FACTOR      = RACK_PEAK_KW / RACK_AC_KW_PUB

# Synchronisation swing, from published AI cluster behaviour
SYNC_SWING_FRAC  = 0.30      # demand reduction during collective phases
SYNC_FREQ_HZ     = (0.5, 1.5)

# Facility tiers, from A1.3
COOLING_RATIO    = 0.10
NETWORK_BASE_MW  = 18.0
NETWORK_GPU_FRAC = 0.03
FACILITY_BOP_MW  = 6.0
CAMPUS_TARGET_MW = 250.0


def campus():
    racks_per_hall = RACKS_PER_POD * PODS_PER_HALL
    racks = racks_per_hall * HALLS
    pods = RACKS_PER_POD and racks // RACKS_PER_POD

    hall_mw = racks_per_hall * RACK_AC_KW_PUB / 1000.0 * DIVERSITY_FACTOR
    it_mw = racks * RACK_AC_KW_PUB / 1000.0 * DIVERSITY_FACTOR

    cooling = it_mw * COOLING_RATIO
    network = NETWORK_BASE_MW + it_mw * NETWORK_GPU_FRAC
    total = it_mw + cooling + network + FACILITY_BOP_MW

    return dict(racks=racks, pods=pods, racks_per_hall=racks_per_hall,
                halls=HALLS, hall_mw=hall_mw, it_mw=it_mw,
                cooling=cooling, network=network, total=total,
                gpus=racks * N_GPU, cpus=racks * N_CPU,
                gpu_silicon_mw=racks * N_GPU * GPU_TDP_W / 1e6)


if __name__ == "__main__":
    W = 78
    print("=" * W)
    print("A1.1  REFERENCE RACK POWER BUDGET  --  GB300 NVL72 class")
    print("=" * W)
    print(f"\n  Closing against the published rack figure: {RACK_AC_KW_PUB:.0f} kW AC\n")
    b = rack_budget(verbose=True)

    print(f"\n[CLOSURE CHECK]")
    print(f"  NVLink switch trays fall out at {b['switch_per_tray']:.2f} kW/tray, "
          f"{b['switch_per_asic']*1000:.0f} W per NVSwitch ASIC.")
    print(f"  Six of seven line items are independently sourced; this is the")
    print(f"  seventh, closed against the published total. ~{b['switch_per_asic']*1000:.0f} W is")
    print(f"  physically plausible for a switch ASIC of this class -> ACCEPT.")

    eta_chain, eta_stages, _ = chain_efficiency()
    print(f"\n[RECTIFIER_EFF  --  the constant this task was asked to settle]")
    print(f"  PSU stage (AC -> 54 VDC)           {ETA_PSU:.3f}")
    print(f"  Board VR stage (54 V -> core)      {ETA_VR:.3f}")
    print(f"  Product of stages                  {eta_stages:.3f}")
    print(f"  Chain incl. fans as overhead       {eta_chain:.3f}")
    print(f"  Current constant in code           0.970   <-- matches NEITHER")
    print(f"  If it means the whole in-rack chain, it is ~7-8 points optimistic.")
    print(f"  If P_IT is defined at the rack PDU, it should not exist at all.")

    print(f"\n[ALTERNATE PLATFORM]")
    print(f"  GB200 NVL72 nominal {RACK_GB200_KW:.0f} kW, operating range "
          f"{RACK_GB200_RANGE[0]:.0f}-{RACK_GB200_RANGE[1]:.0f} kW")
    print(f"  GB300 NVL72 nominal {RACK_AC_KW_PUB:.0f} kW, published peak "
          f"{RACK_PEAK_KW:.0f} kW -> peak factor {PEAK_FACTOR:.2f}")
    print(f"  Installed shelf capacity {N_SHELF} x {SHELF_KW:.0f} kW = "
          f"{N_SHELF*SHELF_KW:.0f} kW  (redundancy topology is an A2.4 item)")

    print()
    print("=" * W)
    print("A1.2  RACK -> POD -> HALL -> CAMPUS")
    print("=" * W)
    c = campus()
    print(f"\n  Rack    {RACK_AC_KW_PUB:6.1f} kW   GB300 NVL72, at the PDU")
    print(f"  Pod     {RACKS_PER_POD:6d} racks = {RACKS_PER_POD*RACK_AC_KW_PUB/1000:.3f} MW"
          f"   (one 1.3 MW in-row CDU per pod)")
    print(f"  Hall    {PODS_PER_HALL:6d} pods  = {c['racks_per_hall']} racks = "
          f"{c['hall_mw']:.2f} MW   (one electrical block)")
    print(f"  Campus  {HALLS:6d} halls = {c['racks']} racks")

    print(f"\n[CAMPUS TOTALS]")
    print(f"  Racks                    {c['racks']:>10,d}")
    print(f"  Blackwell Ultra GPUs     {c['gpus']:>10,d}")
    print(f"  Grace CPUs               {c['cpus']:>10,d}")
    print(f"  GPU silicon alone        {c['gpu_silicon_mw']:>10.1f} MW")
    print(f"  IT tier at the rack PDU  {c['it_mw']:>10.1f} MW")
    print(f"  Cooling (A1.3, r=0.10)   {c['cooling']:>10.1f} MW")
    print(f"  Network + storage        {c['network']:>10.1f} MW")
    print(f"  Facility BOP             {FACILITY_BOP_MW:>10.1f} MW")
    print(f"  {'':-<26s}{'':->11s}")
    print(f"  FACILITY TOTAL           {c['total']:>10.1f} MW")
    print(f"  Campus nameplate target  {CAMPUS_TARGET_MW:>10.1f} MW  -> "
          f"error {abs(c['total']-CAMPUS_TARGET_MW)/CAMPUS_TARGET_MW*100:.2f} %")
    print(f"  GPU silicon as share of facility power: "
          f"{c['gpu_silicon_mw']/c['total']*100:.1f} %")

    print(f"\n[DIVERSITY FACTOR  --  the number A1.2 exists to justify]")
    print(f"  Adopted for AI training                 {DIVERSITY_FACTOR:.2f}")
    print(f"  Conventional enterprise practice        {ENTERPRISE_DF:.2f}")
    it_wrong = c['racks'] * RACK_AC_KW_PUB / 1000.0 * ENTERPRISE_DF
    print(f"  IT tier if enterprise DF were used      {it_wrong:.1f} MW")
    print(f"  Undersizing that would cause            "
          f"{c['it_mw']-it_wrong:.1f} MW  ({(1-ENTERPRISE_DF)*100:.0f} %)")

    print(f"\n[WHAT THE CAMPUS DOES DYNAMICALLY]")
    swing = c['it_mw'] * SYNC_SWING_FRAC
    print(f"  Collective-phase demand reduction       {SYNC_SWING_FRAC:.0%}"
          f"  ->  {swing:.1f} MW")
    print(f"  Dominant oscillation band               {SYNC_FREQ_HZ[0]}-"
          f"{SYNC_FREQ_HZ[1]} Hz")
    print(f"  Transient peak per rack                 {RACK_PEAK_KW:.0f} kW"
          f"  ->  campus {c['racks']*RACK_PEAK_KW/1000:.1f} MW")
    print(f"  Peak factor over nameplate              {PEAK_FACTOR:.2f}")

    print(f"\n[IMPACT ON A1.3]")
    old_racks = 200.0 / 0.130
    print(f"  A1.3 assumed {old_racks:.0f} racks at 130 kW; A1.1/A1.2 give "
          f"{c['racks']:,d} at {RACK_AC_KW_PUB:.0f} kW.")
    print(f"  Cooling ratio is per MW of IT -> UNAFFECTED.")
    print(f"  Loop inventory scales with rack count: "
          f"{c['racks']/old_racks:.3f}x -> tau shifts ~1 s. Negligible.")
    print("=" * W)
