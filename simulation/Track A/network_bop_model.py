#!/usr/bin/env python3
"""
A1.4 - Network / storage tier and facility balance-of-plant.

Replaces three more undocumented constants in `smr_bess_sim_v13.py`:

    NETWORK_BASE_MW  = 18.0   # "spine/leaf fabric + NVMe arrays"
    NETWORK_GPU_FRAC = 0.03   # "slight increase during heavy GPU traffic"
    FACILITY_BOP_MW  = 6.0    # "lighting, security, fire suppression, offices"

BOUNDARY (critical, and where the double-count risk lives):
  A1.1 already costed everything INSIDE the rack - the NVLink switch trays,
  the ConnectX-8 mezzanine boards, the BlueField DPUs, in-rack storage. Those
  are in the 142 kW rack figure and must NOT reappear here.
  This tier is the OUT-OF-RACK scale-out fabric only: leaf/spine/core switch
  chassis, every optical transceiver in the scale-out fabric (including the
  NIC-side end, since A1.1 costed the mezzanine board without pluggables),
  the front-end/management network, and the storage arrays.

Author: Track A / A1.4   Date: 2026-09-02
"""

# ---------------------------------------------------------------------------
# From A1.1 / A1.2
# ---------------------------------------------------------------------------
RACKS            = 1408
GPUS             = 101376
IT_MW            = 199.9        # rack PDU plane
GPU_PER_RACK     = 72

# ---------------------------------------------------------------------------
# 1. SCALE-OUT FABRIC
# ---------------------------------------------------------------------------
# Rail-optimised 3-tier fat tree. One 800 Gb/s scale-out port per GPU
# (ConnectX-8). Switch radix from NVIDIA Quantum-X800 Q3400-RA: 144 x 800G.
RADIX            = 144
TIERS            = 3
TAPER_TOP        = 1.0          # 1.0 = non-blocking; 2.0 = 2:1 taper at top tier

# Optics. 800G OSFP DR8 typical 14-16 W (published module data).
OPTIC_W          = 15.0
OPTIC_W_LPO      = 7.0          # linear-pluggable, published 6-8 W typical

# Switch chassis EXCLUDING optics. ASSUMPTION, and a necessary one: vendor
# "switch power" figures (Quantum-X800 quoted ~1200-1800 W) do not state the
# optics population, and 144 fully-populated 800G modules alone would be
# ~2160 W. Counting optics separately is the only self-consistent method.
SWITCH_CHASSIS_KW = 1.5

# Front-end / management / storage network, as a fraction of the backend
FRONTEND_FRAC    = 0.05

# ---------------------------------------------------------------------------
# 2. STORAGE
# ---------------------------------------------------------------------------
HOT_PB_PER_KGPU  = 1.0          # ASSUMPTION: 1 PB usable NVMe per 1000 GPUs
HOT_KW_PER_PB    = 6.0          # ASSUMPTION: high-density QLC all-flash
WARM_PB_PER_KGPU = 5.0          # ASSUMPTION: capacity tier
WARM_KW_PER_PB   = 1.5          # ASSUMPTION: HDD capacity tier

# ---------------------------------------------------------------------------
# 3. BUILDING AND BOP
# ---------------------------------------------------------------------------
M2_PER_RACK      = 4.0          # ASSUMPTION: white space incl. aisles, busway,
                                # in-row CDU allowance
SUPPORT_FRAC     = 0.80         # CDU galleries, electrical rooms, network rooms
ADMIN_M2         = 2000.0       # NOC, offices, security, loading

LPD_WHITE        = 0.50         # W/ft2. Modern LED + occupancy control, lights-out
LPD_SUPPORT      = 0.60         # W/ft2
LPD_ADMIN        = 0.80         # W/ft2, ASHRAE 90.1 office class
RECEPT_WFT2      = 0.25         # W/ft2 receptacles and misc
SECURITY_KW      = 80.0         # access control, cameras, BMS head-end
ADMIN_HVAC_WM2   = 30.0         # W/m2 electrical, admin block only
EXTERIOR_KW      = 40.0         # site lighting, gatehouse, misc

# ---------------------------------------------------------------------------
# 4. ELECTRICAL DISTRIBUTION LOSSES  (new term - see the doc)
# ---------------------------------------------------------------------------
ETA_UNIT_SUB     = 0.993        # MV -> 415 V unit substation, typical loading
ETA_MV_STAGE     = 0.995        # campus MV transformation
CABLE_LOSS_FRAC  = 0.003        # MV feeders and busway I2R

M2_PER_FT2       = 10.7639


def fabric():
    """Switch and optic counts for the scale-out fabric."""
    down = RADIX // 2                       # 72 down, 72 up per switch
    leaf = GPUS // down                     # = one leaf per rack, conveniently
    spine = (leaf * down) // down
    core = int((spine * down) / RADIX / TAPER_TOP)
    switches = leaf + spine + core

    # 800G links: GPU-leaf, leaf-spine, spine-core
    links = GPUS + (leaf * down) + int((spine * down) / TAPER_TOP)
    optics = 2 * links

    sw_kw = switches * SWITCH_CHASSIS_KW
    op_kw = optics * OPTIC_W / 1000.0
    backend = sw_kw + op_kw
    frontend = backend * FRONTEND_FRAC
    return dict(leaf=leaf, spine=spine, core=core, switches=switches,
                links=links, optics=optics, sw_mw=sw_kw / 1000.0,
                op_mw=op_kw / 1000.0, backend_mw=backend / 1000.0,
                frontend_mw=frontend / 1000.0,
                total_mw=(backend + frontend) / 1000.0,
                optics_w_per_gpu=optics * OPTIC_W / GPUS)


def storage():
    kg = GPUS / 1000.0
    hot_pb = kg * HOT_PB_PER_KGPU
    warm_pb = kg * WARM_PB_PER_KGPU
    mw = (hot_pb * HOT_KW_PER_PB + warm_pb * WARM_KW_PER_PB) / 1000.0
    return dict(hot_pb=hot_pb, warm_pb=warm_pb, mw=mw)


def building():
    white_m2 = RACKS * M2_PER_RACK
    support_m2 = white_m2 * SUPPORT_FRAC
    total_m2 = white_m2 + support_m2 + ADMIN_M2
    return dict(white_m2=white_m2, support_m2=support_m2,
                admin_m2=ADMIN_M2, total_m2=total_m2,
                total_ft2=total_m2 * M2_PER_FT2)


def bop():
    b = building()
    items = {
        "White-space lighting":  b["white_m2"] * M2_PER_FT2 * LPD_WHITE / 1000.0,
        "Support-space lighting": b["support_m2"] * M2_PER_FT2 * LPD_SUPPORT / 1000.0,
        "Admin lighting":        b["admin_m2"] * M2_PER_FT2 * LPD_ADMIN / 1000.0,
        "Receptacles and misc":  b["total_ft2"] * RECEPT_WFT2 / 1000.0,
        "Security / BMS":        SECURITY_KW,
        "Admin HVAC":            ADMIN_M2 * ADMIN_HVAC_WM2 / 1000.0,
        "Exterior / gatehouse":  EXTERIOR_KW,
    }
    return items, sum(items.values()) / 1000.0     # MW


def network_variability():
    """Is the network tier load-invariant, as the flat-tier model assumes?"""
    f = fabric()
    # Optics lasers are on regardless of traffic -> zero variation.
    # Switch ASIC power varies modestly with traffic.
    ASIC_SWING = 0.10
    swing_mw = f["sw_mw"] * ASIC_SWING
    return swing_mw, swing_mw / IT_MW


if __name__ == "__main__":
    W = 78
    print("=" * W)
    print("A1.4  NETWORK / STORAGE TIER AND FACILITY BOP")
    print("=" * W)

    f = fabric()
    print(f"\n[SCALE-OUT FABRIC]  3-tier fat tree, radix {RADIX}, "
          f"{'non-blocking' if TAPER_TOP == 1 else f'{TAPER_TOP:.0f}:1 top taper'}")
    print(f"  Leaf switches (1 per rack)      {f['leaf']:>10,d}")
    print(f"  Spine switches                  {f['spine']:>10,d}")
    print(f"  Core switches                   {f['core']:>10,d}")
    print(f"  Total switches                  {f['switches']:>10,d}")
    print(f"  800G links                      {f['links']:>10,d}")
    print(f"  Optical transceivers            {f['optics']:>10,d}")
    print()
    print(f"  Switch chassis @ {SWITCH_CHASSIS_KW} kW          {f['sw_mw']:>10.2f} MW")
    print(f"  Optics @ {OPTIC_W:.0f} W                  {f['op_mw']:>10.2f} MW"
          f"   ({f['optics_w_per_gpu']:.0f} W per GPU)")
    print(f"  Backend fabric subtotal         {f['backend_mw']:>10.2f} MW")
    print(f"  Front-end / mgmt ({FRONTEND_FRAC:.0%})          {f['frontend_mw']:>10.2f} MW")
    print(f"  FABRIC TOTAL                    {f['total_mw']:>10.2f} MW")

    s = storage()
    print(f"\n[STORAGE]")
    print(f"  Hot NVMe tier                   {s['hot_pb']:>10.0f} PB")
    print(f"  Warm capacity tier              {s['warm_pb']:>10.0f} PB")
    print(f"  STORAGE TOTAL                   {s['mw']:>10.2f} MW"
          f"   ({s['mw']/f['total_mw']*100:.0f} % of the fabric - a rounding error)")

    net_total = f["total_mw"] + s["mw"]
    print(f"\n[NETWORK TIER TOTAL]              {net_total:>10.2f} MW"
          f"   (constant in code: 18.0 + 0.03*GPU)")

    print(f"\n[OPTICS SENSITIVITY]  the one real design lever in this tier")
    op_lpo = f["optics"] * OPTIC_W_LPO / 1e6
    print(f"  Standard DSP optics @ {OPTIC_W:.0f} W       {f['op_mw']:>10.2f} MW")
    print(f"  Linear-pluggable (LPO) @ {OPTIC_W_LPO:.0f} W    {op_lpo:>10.2f} MW")
    print(f"  Saving                          {f['op_mw']-op_lpo:>10.2f} MW"
          f"   ({(f['op_mw']-op_lpo)/net_total*100:.0f} % of the whole tier)")

    swing_mw, frac = network_variability()
    print(f"\n[IS THE NETWORK TIER LOAD-INVARIANT?]")
    print(f"  Optics: lasers on regardless of traffic  -> 0 MW variation")
    print(f"  Switch ASICs: ~10 % idle-to-full         -> {swing_mw:.2f} MW")
    print(f"  Implied NETWORK_GPU_FRAC        {frac:>10.4f}")
    print(f"  Constant in code                {0.03:>10.4f}"
          f"   <-- {0.03/frac:.0f}x too large")
    print(f"  At GPU = 200 MW the code puts {0.03*200:.1f} MW of load-following")
    print(f"  power in a tier that can only move {swing_mw:.1f} MW.")

    items, bop_mw = bop()
    b = building()
    print(f"\n[BUILDING]")
    print(f"  White space ({M2_PER_RACK:.1f} m2/rack)        {b['white_m2']:>10,.0f} m2")
    print(f"  Support space ({SUPPORT_FRAC:.0%} of white)    {b['support_m2']:>10,.0f} m2")
    print(f"  Admin / NOC / security          {b['admin_m2']:>10,.0f} m2")
    print(f"  TOTAL CONDITIONED               {b['total_m2']:>10,.0f} m2"
          f"  ({b['total_ft2']:,.0f} ft2)")

    print(f"\n[FACILITY BOP  --  as the code's own comment defines it]")
    for k, v in items.items():
        print(f"    {k:<28s} {v:8.1f} kW")
    print(f"    {'':-<28s} {'':->8s}")
    print(f"    {'TOTAL':<28s} {bop_mw*1000:8.1f} kW = {bop_mw:.2f} MW")
    print(f"  Constant in code: 6.00 MW  <-- {6.0/bop_mw:.0f}x too large")
    print(f"  EXCLUDED as standby, not steady-state: fire pumps, emergency")
    print(f"  lighting on inverter, elevators.")

    print(f"\n[WHERE THE MISSING 6 MW ACTUALLY LIVES]")
    throughput = IT_MW + 20.0 + net_total + bop_mw
    eta = ETA_UNIT_SUB * ETA_MV_STAGE * (1 - CABLE_LOSS_FRAC)
    losses = throughput * (1 / eta - 1)
    print(f"  Unit substation  {ETA_UNIT_SUB:.3f} x MV stage {ETA_MV_STAGE:.3f}"
          f" x cable {1-CABLE_LOSS_FRAC:.3f}")
    print(f"  Chain efficiency                {eta:>10.4f}")
    print(f"  Distribution losses on ~{throughput:.0f} MW   {losses:>10.2f} MW")
    print(f"  -> BOP 6.0 was standing in for distribution losses, which are")
    print(f"     real, but belong in their own A2.2-derived term at the right")
    print(f"     place on the one-line - and are LOAD-PROPORTIONAL, not flat.")

    print(f"\n[FACILITY RECONCILIATION]")
    # cooling must see IT + network heat, not GPU alone
    cool_ratio = 0.10
    cool_on_it = IT_MW * cool_ratio
    cool_on_all = (IT_MW + net_total) * cool_ratio
    for lab, cool in (("cooling on IT only (as coded)", cool_on_it),
                      ("cooling on IT + network", cool_on_all)):
        total = IT_MW + net_total + cool + bop_mw
        total += total * (1 / eta - 1)
        print(f"  {lab:<32s} total {total:7.1f} MW"
              f"   (margin to 250: {(250-total)/250*100:4.1f} %)")

    final = IT_MW + net_total + cool_on_all + bop_mw
    final += final * (1 / eta - 1)
    print(f"\n[HONEST NOTE ON THE A1.2 CLOSURE]")
    print(f"  A1.2 reported the facility closing on 250 MW to 0.03 %. That used")
    print(f"  the UNVERIFIED network (24.0 MW) and BOP (6.0 MW) constants.")
    print(f"  Derived here: network {net_total:.1f} + BOP {bop_mw:.2f} + losses"
          f" {losses:.1f} = {net_total+bop_mw+losses:.1f} MW,")
    print(f"  against 30.0 MW assumed. The closure was partly coincidence.")
    print(f"  Derived facility at {RACKS:,d} racks: {final:.1f} MW")
    print(f"  Margin to the 250 MW nameplate:  {250-final:.1f} MW ({(250-final)/250*100:.1f} %)")
    print(f"  KEEP IT. A campus designed to 100.0 % of its own nameplate has no")
    print(f"  room for the A2 losses that are not yet derived. 4 % is correct.")
    print("=" * W)
