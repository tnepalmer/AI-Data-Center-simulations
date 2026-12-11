#!/usr/bin/env python3
"""
A9 -- Campus physical layout model.

Derives the physical geometry of the 250 MW AI data center campus from the frozen
Track A load model, the A2 electrical architecture and sourced equipment
dimensions.  The project has an electrical one-line (A2.7) but has never had a
plot plan; this is the model that produces one.

Every input carries a provenance class:
    SOURCED   -- manufacturer documentation, a standard, or a published figure
    PROJECT   -- a frozen Track A / A2 figure, already on the record
    DERIVED   -- computed here from the above
    ASSUMED   -- an engineering assumption made here, stated so it can be attacked

Run:  python3 site_layout_model.py            (prints the schedule)
      python3 site_layout_model.py --json     (emits site_layout.json)
"""
import json
import sys

M2_PER_ACRE = 4046.86
FT = 0.3048

P = {}   # provenance register: name -> (value, unit, class, source)


def put(name, value, unit, cls, source):
    P[name] = dict(value=value, unit=unit, cls=cls, source=source)
    return value


# ----------------------------------------------------------------- 1 · THE LOAD
# Frozen by the Track A W5 freeze (decision A-W5, effective 21 Sep 2026).
RACKS_TOTAL = put("racks_total", 1408, "racks", "PROJECT", "A1.2 -- 8 halls x 176")
RACKS_HALL  = put("racks_per_hall", 176, "racks", "PROJECT", "A1.2")
RACKS_POD   = put("racks_per_pod", 8, "racks", "PROJECT", "A1.2 -- one 1.3 MW in-row CDU per pod")
HALLS       = put("halls", 8, "halls", "PROJECT", "A1.2")
PODS_HALL   = RACKS_HALL // RACKS_POD                      # 22
RACK_KW     = put("rack_kw_pdu", 142.0, "kW", "PROJECT", "A1.1-a -- GB300 NVL72 at the rack PDU")
RACK_KW_PK  = put("rack_kw_peak", 155.0, "kW", "SOURCED", "HPE/Lenovo QuickSpecs -- 135 kW TDP, 155 kW peak")
IT_MW       = put("it_mw", 199.9, "MW", "PROJECT", "A1.2")
HALL_MW     = put("hall_mw", 24.99, "MW", "PROJECT", "A1.2 -- one electrical block")
NET_MW      = put("network_mw", 16.5, "MW", "PROJECT", "A1.4 -- NETWORK_BASE_MW, air-cooled in the halls")
BOP_MW      = put("bop_mw", 0.3, "MW", "PROJECT", "A1.4 -- FACILITY_BOP_MW")
LOSS_MW     = put("loss_mw", 3.6, "MW", "PROJECT", "A1.4 -- distribution losses, T5")
COOL_MW     = put("cooling_mw", 21.6, "MW", "PROJECT", "A1.3 / A1.7 -- cooling tier at design day")
CHILLER_FR  = put("chiller_fraction", 0.30, "-", "PROJECT", "A1.3 case B (recommended)")

# ------------------------------------------------- 2 · WHITE SPACE, FROM A1.4
# A1.4 sized the building for the BOP tier.  Those areas are already on the
# record and this model must reproduce them from geometry, not restate them.
A14_WS_PER_RACK = put("a14_ws_per_rack", 4.0, "m2/rack", "PROJECT", "A1.4 -- white space basis")
A14_WHITE   = put("a14_white_space", 5632.0, "m2", "PROJECT", "A1.4 -- 1,408 x 4.0")
A14_SUPPORT = put("a14_support", 4506.0, "m2", "PROJECT", "A1.4 -- CDU galleries, electrical, network (80%)")
A14_ADMIN   = put("a14_admin", 2000.0, "m2", "PROJECT", "A1.4 -- admin / NOC / security")
A14_TOTAL   = put("a14_conditioned", 12138.0, "m2", "PROJECT", "A1.4 -- 130,648 sq ft")

# -------------------------------------------------------- 3 · RACK GEOMETRY
# The vendor documents publish TRAY dimensions, not a cabinet envelope.
TRAY_W = put("tray_w", 0.438, "m", "SOURCED", "Lenovo GB300 NVL72 guide -- 438 mm compute tray")
TRAY_D = put("tray_d", 0.766, "m", "SOURCED", "Lenovo GB300 NVL72 guide -- 766 mm compute tray")
RACK_W = put("rack_w", 0.600, "m", "ASSUMED", "Standard 600 mm cabinet envelope; the 438 mm tray fits")
RACK_D = put("rack_d", 1.200, "m", "ASSUMED", "Standard 1200 mm deep cabinet; the 766 mm tray fits")
CDU_W  = put("cdu_w", 0.900, "m", "ASSUMED", "In-row 1.3 MW CDU, one per 8-rack pod (A1.2 cites an HPE reference)")
AISLE  = put("service_aisle", 1.200, "m", "ASSUMED", "Front and rear service access; liquid cooling needs no hot-aisle containment")
XAISLE = put("cross_aisle", 2.400, "m", "ASSUMED", "Central cross aisle, equipment transport")
PERIM  = put("hall_perimeter", 2.000, "m", "ASSUMED", "Wall clearance inside white space")

POD_LEN  = RACKS_POD * RACK_W + CDU_W                       # 5.70 m
ROW_PODS = put("pods_per_row", 2, "pods", "ASSUMED", "2 pods per row -> 11 rows of 16 racks per hall")
ROWS     = PODS_HALL // ROW_PODS                            # 11
ROW_LEN  = ROW_PODS * POD_LEN                               # 11.40 m
ROW_PITCH = RACK_D + 2 * AISLE                              # 3.60 m

ws_len  = ROWS * ROW_PITCH + XAISLE + 2 * PERIM             # along the rows
ws_wid  = ROW_LEN + 2 * PERIM
ws_hall = ws_len * ws_wid
ws_per_rack_derived = ws_hall / RACKS_HALL

# --------------------------------------- 4 · HALL ENVELOPE (white + support)
SUPPORT_RATIO = A14_SUPPORT / A14_WHITE                     # 0.80
support_hall  = ws_hall * SUPPORT_RATIO
hall_area     = ws_hall + support_hall
# Support space sits as a spine along one long face of the white space.
hall_wid = ws_wid + support_hall / ws_len
hall_len = ws_len

# ------------------------------------------------- 5 · UNIT SUBSTATION PADS
SUBS_HALL = put("subs_per_hall", 12, "units", "PROJECT", "A2.2 -- 11 working + 1 standby, one per 2 pods")
SUBS_TOTAL = put("subs_total", 96, "units", "PROJECT", "A2.2 -- campus-wide")
PAD_L = put("pad_l", 6.0, "m", "ASSUMED", "3000 kVA pad-mount unit substation incl. LV section (IEEE C57.12.26 class)")
PAD_W = put("pad_w", 3.0, "m", "ASSUMED", "as above")
PAD_CLR = put("pad_working_clearance", 3.0, "m", "SOURCED",
              "NEC Table 110.34(A), 25.1-75 kV, Condition 3 -- 3.0 m at 34.5 kV")
PAD_GAP = put("pad_gap", 1.5, "m", "ASSUMED", "Side clearance between adjacent pads")

pads_per_face = SUBS_HALL // 2
pad_pitch = PAD_L + PAD_GAP                                 # 7.5 m along the face
pad_face_len = pads_per_face * pad_pitch
pad_strip_depth = PAD_W + PAD_CLR                           # 6.0 m

# ------------------------------------------------------------ 6 · HALL PLOT
plot_len = max(hall_len, pad_face_len)
plot_wid = hall_wid + 2 * pad_strip_depth
plot_area = plot_len * plot_wid

# --------------------------------------------- 7 · CAMPUS HALL BLOCK + ROADS
ROAD_W = put("road_width", 8.0, "m", "ASSUMED", "Two-way service road, fire apparatus access")
GRID_X = put("halls_x", 4, "halls", "ASSUMED", "4 x 2 hall grid")
GRID_Y = 2
block_len = GRID_X * plot_len + (GRID_X + 1) * ROAD_W
block_wid = GRID_Y * plot_wid + (GRID_Y + 1) * ROAD_W
block_area = block_len * block_wid

# ------------------------------------------- 8 · HEAT REJECTION, DATA CENTER
# Everything electrical in the halls becomes heat, and the pump and fan work
# upstream of the dry coolers lands in the water too (A1.3 section 4).
q_dc = IT_MW + NET_MW + BOP_MW + COOL_MW * 0.75
DRY_L = put("drycooler_l", 12.5, "m", "SOURCED", "DCX 2 MW optimized dry cooler -- 12500 x 2580 x 2390 mm")
DRY_W = put("drycooler_w", 2.58, "m", "SOURCED", "as above")
DRY_KW_RATED = put("drycooler_kw_rated", 2000.0, "kW", "SOURCED", "DCX -- 2000 kW at 35 C ambient, fluid 60/40 C")
DRY_KW_SITE = put("drycooler_kw_derated", 1500.0, "kW", "ASSUMED",
                  "Derated 25% for W45 supply against a hot-dry design ambient (A1.3 A12, Phoenix class)")
DRY_ROW_GAP = put("drycooler_row_gap", 4.0, "m", "ASSUMED", "Service aisle and air path between rows")
DRY_PER_ROW = put("drycoolers_per_row", 16, "units", "ASSUMED", "Row length ~200 m")

n_dry = int(-(-q_dc * 1000 // DRY_KW_SITE))
dry_rows = int(-(-n_dry // DRY_PER_ROW))
dry_field_len = DRY_PER_ROW * DRY_L
dry_field_wid = dry_rows * (DRY_W + DRY_ROW_GAP)
dry_field_area = dry_field_len * dry_field_wid
CDU_TO_FIELD = put("cdu_to_field", 200.0, "m", "PROJECT",
                   "A1.3 assumption A13 -- dry-cooler field ~200 m from each CDU gallery")

# --------------------------------------------------------------- 9 · STORAGE
# Track C's requirement is a grid-forming INVERTER rating, not a reactor rating.
GFM_MW = put("gfm_inverter_mw", 300.0, "MW", "PROJECT",
             "C2.4-a -- 212 MW hard floor, 275 MW for the checkpoint, 300 MW margin policy")
MP_MW  = put("megapack_mw", 1.927, "MW", "SOURCED", "Tesla Megapack 2 XL datasheet -- 2-hour configuration")
MP_MWH = put("megapack_mwh", 3.854, "MWh", "SOURCED", "as above")
MP_L   = put("megapack_l", 8.80, "m", "SOURCED", "Tesla Megapack 2 XL -- 8800 x 1650 x 2785 mm, 38,100 kg")
MP_W   = put("megapack_w", 1.65, "m", "SOURCED", "as above")
MP_ROW_GAP = put("megapack_row_gap", 3.0, "m", "ASSUMED", "Row separation; NFPA 855 siting to be confirmed")
MP_END_GAP = put("megapack_end_gap", 0.6, "m", "ASSUMED", "End-to-end gap within a row")
MP_PER_ROW = put("megapacks_per_row", 10, "units", "ASSUMED", "Row length ~94 m")

n_mp = int(-(-GFM_MW // MP_MW))
mp_mwh = n_mp * MP_MWH
mp_rows = int(-(-n_mp // MP_PER_ROW))
mp_yard_len = MP_PER_ROW * (MP_L + MP_END_GAP)
mp_yard_wid = mp_rows * (MP_W + MP_ROW_GAP)
mp_yard_area = mp_yard_len * mp_yard_wid

FW_MW = put("flywheel_mw", 42.5, "MW", "PROJECT", "A6.0 / trade study -- Active Power CleanSource HD, fast layer")
fw_area = put("flywheel_building", 600.0, "m2", "ASSUMED", "Conditioned building, 30 x 20 m")

# --------------------------------------------------------- 10 · THE SMR ISLAND
SMR_MODULES = put("smr_modules", 4, "modules", "PROJECT", "A6.0-a -- NuScale VOYGR-4, 4 x 77 MWe")
SMR_MWE = put("smr_mwe", 308.0, "MWe", "PROJECT", "Published rating, 4 x 77")
NPM_MWT = put("npm_mwt", 250.0, "MWt", "SOURCED", "NuScale Power Module -- 250 MWt / 77 MWe class")
BAY = put("module_bay", 20 * FT, "m", "SOURCED", "Frontiers 2023 -- module bay ~20 ft square x 53 ft deep")
BAY_DEEP = put("module_bay_depth", 53 * FT, "m", "SOURCED", "as above")
CONT_H = put("containment_h", 76 * FT, "m", "SOURCED", "Frontiers 2023 -- containment nominally 76 ft tall")
CONT_D = put("containment_d", 19 * FT, "m", "SOURCED", "Frontiers 2023 -- 19 ft diameter")
EPZ = put("epz", 300.0, "m", "SOURCED",
          "NuScale site-boundary EPZ; Frontiers 2023 references ~1,000 ft / 300 m")

smr_mwt = SMR_MODULES * NPM_MWT
smr_reject_mwt = smr_mwt - SMR_MWE          # condenser duty, ignoring house load
rb_len = put("reactor_building_l", 60.0, "m", "ASSUMED",
             "4 bays at 6.1 m plus refuelling, handling and pool margin")
rb_wid = put("reactor_building_w", 40.0, "m", "ASSUMED", "as above")
tg_len = put("turbine_building_l", 80.0, "m", "ASSUMED", "4 skid-mounted turbine generators")
tg_wid = put("turbine_building_w", 40.0, "m", "ASSUMED", "as above")
# The reactor's own heat rejection, which dwarfs the data center's.
smr_n_dry = int(-(-smr_reject_mwt * 1000 // DRY_KW_SITE))
mdct_area = put("smr_cooling_area", 100.0 * 60.0, "m2", "ASSUMED",
                "Multi-cell mechanical-draft cooling tower and basin; a dry-cooled "
                "alternative would need ~%d of the same 1.5 MW units" % smr_n_dry)
smr_island = (rb_len * rb_wid + tg_len * tg_wid + mdct_area) * 2.2
put("smr_island_grossup", 2.2, "-", "ASSUMED", "Roads, security perimeter, aux buildings, laydown")

# ------------------------------------------------------- 11 · SWITCHYARD, ADMIN
COLLECTOR_KV = put("collector_kv", 138.0, "kV", "PROJECT", "A2.1 -- 138 kV collector")
MV_KV = put("mv_kv", 34.5, "kV", "PROJECT", "A2.8-c -- campus MV, one MV_KV constant in both layers")
sy_area = put("switchyard", 120.0 * 90.0, "m2", "ASSUMED", "138 kV / 34.5 kV yard, 5 MV feeders off bus 4")
admin_area = A14_ADMIN

# ------------------------------------------------------------- 12 · THE SITE
SETBACK = put("perimeter_setback", 30.0, "m", "ASSUMED", "Security standoff and perimeter road")
built = (block_area + dry_field_area + mp_yard_area + fw_area
         + smr_island + sy_area + admin_area)
CIRC = put("circulation_grossup", 1.35, "-", "ASSUMED",
           "Roads, stormwater, laydown, construction access and the 200 m CDU-to-field run")
equip_area = built * CIRC
equip_side = equip_area ** 0.5

# THE BINDING CONSTRAINT IS NOT THE EQUIPMENT.
# NuScale's plume-exposure EPZ terminates at the SITE BOUNDARY, so the parcel has
# to extend at least the EPZ radius from the reactor in every direction.  A
# rectangle that encloses that circle is the floor on land area, and it is larger
# than everything the equipment needs put together.
epz_circle = 3.141592653589793 * EPZ ** 2
epz_parcel_side = 2 * EPZ
epz_parcel = epz_parcel_side ** 2
site_area = max(equip_area, epz_parcel)
site_binding = "EPZ" if epz_parcel > equip_area else "equipment"
site_acres = site_area / M2_PER_ACRE
coverage = built / site_area
mw_per_acre = IT_MW / site_acres
site_side = site_area ** 0.5


def main():
    D = dict(
        pods_per_hall=PODS_HALL, rows_per_hall=ROWS,
        pod_row_length_m=round(POD_LEN, 2), row_pitch_m=round(ROW_PITCH, 2),
        white_space_hall_m2=round(ws_hall, 1),
        white_space_hall_m=(round(ws_wid, 1), round(ws_len, 1)),
        ws_per_rack_derived=round(ws_per_rack_derived, 2),
        ws_per_rack_a14=A14_WS_PER_RACK,
        white_space_campus_m2=round(ws_hall * HALLS, 1),
        hall_envelope_m=(round(hall_wid, 1), round(hall_len, 1)),
        hall_area_m2=round(hall_area, 1),
        conditioned_campus_m2=round((hall_area * HALLS) + admin_area, 1),
        conditioned_a14_m2=A14_TOTAL,
        pad_strip_depth_m=round(pad_strip_depth, 1),
        pads_per_face=pads_per_face, pad_face_len_m=round(pad_face_len, 1),
        hall_plot_m=(round(plot_wid, 1), round(plot_len, 1)),
        hall_block_m=(round(block_wid, 1), round(block_len, 1)),
        hall_block_m2=round(block_area, 1),
        q_datacenter_mwt=round(q_dc, 1),
        drycoolers=n_dry, drycooler_rows=dry_rows,
        dry_field_m=(round(dry_field_wid, 1), round(dry_field_len, 1)),
        dry_field_m2=round(dry_field_area, 1),
        megapacks=n_mp, megapack_mwh_total=round(mp_mwh, 1), megapack_rows=mp_rows,
        bess_yard_m=(round(mp_yard_wid, 1), round(mp_yard_len, 1)),
        bess_yard_m2=round(mp_yard_area, 1),
        smr_mwt=smr_mwt, smr_reject_mwt=round(smr_reject_mwt, 1),
        smr_reject_ratio=round(smr_reject_mwt / q_dc, 2),
        smr_drycoolers_equiv=smr_n_dry,
        smr_island_m2=round(smr_island, 1),
        switchyard_m2=sy_area,
        built_m2=round(built, 1),
        equipment_driven_m2=round(equip_area, 1),
        equipment_driven_acres=round(equip_area / M2_PER_ACRE, 1),
        epz_circle_m2=round(epz_circle, 1),
        epz_circle_acres=round(epz_circle / M2_PER_ACRE, 1),
        epz_parcel_m=(epz_parcel_side, epz_parcel_side),
        site_binding_constraint=site_binding,
        site_m2=round(site_area, 1), site_acres=round(site_acres, 1),
        site_side_m=round(site_side, 1),
        built_coverage=round(coverage, 3),
        mw_it_per_acre=round(mw_per_acre, 2),
        kw_per_m2_white=round(IT_MW * 1000 / (ws_hall * HALLS), 1),
        catalogue_check_megapack=(
            "ESS catalogue in smr_bess_sim_v13.py carries Megapack 2XL at "
            "3.9 MW / 15.6 MWh per unit; the Tesla datasheet is 1.927 MW / "
            "3.854 MWh (2 h). 2.0x on power, 4.0x on energy -- RAISE AS A DEFECT."),
    )
    if "--json" in sys.argv:
        json.dump(dict(derived=D, provenance=P), open("site_layout.json", "w"), indent=2)
        print("wrote site_layout.json")
        return
    w = 34
    print("=" * 74)
    print("A9 -- CAMPUS PHYSICAL LAYOUT, DERIVED".center(74))
    print("=" * 74)
    for k, v in D.items():
        print(f"  {k:<{w}} {v}")
    print("-" * 74)
    n = {c: sum(1 for x in P.values() if x['cls'] == c) for c in
         ("SOURCED", "PROJECT", "DERIVED", "ASSUMED")}
    print("  provenance:", ", ".join(f"{k} {v}" for k, v in n.items() if v))
    print("=" * 74)


if __name__ == "__main__":
    main()
