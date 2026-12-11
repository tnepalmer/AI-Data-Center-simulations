# ⚠ READ BEFORE STARTING A2 — Items Track A1 Hands You

**Created:** 2026-09-03, at the end of A1 · **Owner:** A2.1–A2.6
**Source documents:** `A1_1_A1_2_rack_and_campus.md`, `A1_3_cooling_load_derivation.md`,
`A1_4_network_and_bop.md`, `A1_5_tiers_and_critical_load.md`,
`A1_6_pue_wue_verification.md`

A1 did not just produce constants. It produced **six findings it could not
close**, all of which land in A2. Two of them are the checks that **FAILED** in
the A1.6 verification. This file exists so none of them get rediscovered in
November.

---

## THE TWO FAILED A1.6 CHECKS — these must be explicitly answered in A2

A1.6 ran nine sanity checks on the completed load model. Seven passed. **These
two did not**, and both were deferred to A2 rather than fixed, because both are
electrical-design decisions rather than load-model defects.

---

### ✗ FAILED CHECK 1 — Electrical-room heat is not accounted for

> `[FLAG] Electrical-room heat is accounted for`
> `NOT COUNTED: 3.6 MW of transformer and feeder loss is rejected wherever the`
> `equipment sits. If unit substations are indoors, that is 3.6 MW of cooling`
> `load the model does not carry (~17 % of the cooling tier). A2.2 decides`
> `indoor vs outdoor.`

**What is wrong.** The load model computes 3.6 MW of distribution loss but never
asks where that heat goes. All electrical loss becomes heat somewhere. If the
unit substations, switchgear and any centralized UPS sit **inside** the
building, that heat is a cooling load the model does not carry — **17% of the
entire cooling tier**. If they sit on **outdoor pads**, it rejects to ambient
for free and the model is correct as written.

**Owner: A2.2** (unit substation sizing) — the indoor/outdoor decision.

**What A2 must produce.**
1. An explicit indoor-vs-outdoor decision for unit substations and switchgear,
   as a Design Decision Log entry.
2. If indoor: the electrical-room cooling load in MW, and whether it goes on the
   liquid loop or a separate air system. It will be air-cooled, which loads the
   *expensive* residual-air path — roughly 3× the kW/MW of the liquid path.
3. A re-run of `pue_wue_check.py` with that load added. Expect design PUE to
   move from 1.113 toward ~1.13 if indoors.

**Why it matters beyond the number.** Electrical-room cooling is also *critical
load* — losing it cooks the switchgear that is carrying the island. It belongs
in the A1.5 critical-load curve, and it currently is not there.

---

### ✗ FAILED CHECK 2 — Water demand is not a siting non-issue

> `[FLAG] Water demand is not a siting non-issue`
> `313 acre-feet/yr in a hot-dry basin is a permitting item, not a rounding`
> `error. NVIDIA quotes conventional designs at 2.6 M gal/MW/yr; this is`
> `0.44 M gal/MW/yr (6x better) but NOT zero.`

**What is wrong.** The cooling architecture assumes adiabatic assist is
available. Adiabatic assist consumes **386,513 m³/yr = 313 acre-feet/yr =
102 M gal/yr**. Nothing in the project has established that this water can be
obtained. "6× better than a conventional design" is a good sustainability line
and is **not** an argument that wins a water right in a closed basin.

**Owner: site selection, with the trade quantified by A2 and priced by Track D.**

**What A2 must produce.**
1. Confirmation that the assumed site can supply 313 acre-ft/yr, or a decision
   to exercise the dry-only option.
2. The dry-only option is already quantified and **must not be re-derived**:

| | Adiabatic | Dry-only |
|---|---:|---:|
| Cooling ratio | 0.0950 | 0.1281 |
| Facility | 240.8 MW | 248.1 MW |
| Design PUE | 1.113 | 1.146 |
| Annual energy | — | **+54,030 MWh/yr** |
| Water | 386,513 m³/yr | **0** |

**Implied cost of avoided water: $6.99/m³ at $50/MWh.** Southwest industrial
water is typically well under $2/m³, so **adiabatic wins on price**. It is only
the wrong answer if water cannot be bought at any price.

3. If dry-only is selected, the **+7.3 MW is not free to the microgrid** — it
   raises the island load the SMR and BESS must carry, and it raises the
   non-sheddable cooling floor in the C3 critical-load curve.

**The framing for the report:** this is a **site-selection question, not a
cooling question.** The design carries a priced 7.3 MW option to eliminate water
entirely. Whether to exercise it is decided by the basin.

---

## FOUR MORE A1 FINDINGS THAT LAND IN A2

These did not fail a check — they were found during A1 and are simply A2's to
resolve.

### 3. The ANDES line impedances are placeholders — 18× understated
**Owner: A2.2, inherited by A2.3.**

`andes_v12.py` models the campus feeders as
`L_GPU (r=0.001, x=0.006)`, `L_Cool`, `L_Net`, `L_BOP` from bus 4. On
`BASE_MVA = 500` those values produce **0.20 MW of total distribution loss
against 3.6 MW derived.**

They treat a 34.5 kV → 415 V distribution path as if it were a transmission
line. Real distribution is **resistive** (R/X well above 1) and
transformer-dominated.

**This reaches much further than losses.** The same `r` and `x` set:
- voltage regulation at the GPU bus,
- available fault current (and therefore breaker AIC), → **A2.3**
- the **source impedance behind `UV_TRIP_V_PU = 0.70`**, → **A2.3**
- the critical clearing times in the v12 S8/CCT study (18–21+ cycles islanded).

**A2.2 must supply real transformer + feeder impedances, and A2.3 must re-run
the fault and CCT work against them.** Do **not** add a
`DISTRIBUTION_LOSS_FRAC` load constant — losses belong in the network where they
physically occur.

### 4. `RECTIFIER_EFF` is parked at 1.0 pending the A2.4 topology decision
**Owner: A2.4.**

A1 defined P_IT at the **rack PDU**, so the in-rack chain (PSU 0.965 × board VR
0.930 = **0.897**) is already inside the 142 kW rack figure. `RECTIFIER_EFF` is
therefore set to **1.0**.

**If A2.4 selects 800 VDC distribution**, a facility-level rectifier appears
*outside* the rack at a different plane, and a `RECTIFIER_EFF` of roughly
**0.985** becomes legitimate again. NVIDIA claims up to 5% end-to-end efficiency
gain and 45% less copper for 800 VDC versus 415 VAC.

**A2.4 must state which architecture is selected and set the constant
accordingly.** Leaving it at 1.0 silently while adopting 800 VDC would
understate facility load.

### 5. Power-shelf redundancy topology is unresolved across vendor documents
**Owner: A2.4.**

NVIDIA's reference architecture specifies **8 shelves × 33 kW = 264 kW
installed** against a **142 kW** rack. Supermicro's datasheet describes the same
8 shelves as **132 kW total capacity**. Those cannot both be right — the
implied redundancy is somewhere between 4+4 and 7+1, and the documents disagree.

**A2.4 must resolve it**, because it determines rack-level fault tolerance and
feeds directly into the UPS/BBU topology decision.

### 6. The 25 MW hall is the natural electrical block
**Owner: A2.2 — this one is a gift, not a problem.**

A1.2 landed on **8 halls × 176 racks × 142 kW = 25.0 MW per hall**, and A1.3
independently assumed ~35 MW cooling zones with dry-cooler fields ~200 m from
each CDU gallery. **Use 25 MW as the unit substation block** and the two models
stay consistent. If A2.2 picks a different block size, the A1.3 loop-transport
time constant (τ = 130 s) needs a re-check — though the sensitivity is under a
second, so this is a consistency point rather than a risk.

---

## HOW TO CLOSE THIS FILE

A2 is not complete until every item above has either a Design Decision Log entry
or a derived number. When each is closed, mark it here rather than deleting it —
the audit trail is part of the deliverable.

| # | Item | Owner | Status |
|---|---|---|---|
| 1 | Electrical-room heat, indoor vs outdoor | A2.2 | **CLOSED 2026-09-08** — decision A2.2-b: **outdoor pads**, pending high-ambient derate confirmation. Quantified: 3.29 MW of loss → **0.99 MW** of cooling on the residual-air path, PUE 1.113 → **1.118** if indoors. *A1.6's "~1.13" guess is refined DOWN — it treated the whole loss as added facility load, but the loss was already counted; only the rejection power is new.* Outdoor also removes the 48-inch arc-resistant exhaust clearance A2.1 put on ceiling height, and removes the critical-load gap entirely. |
| 2 | Water availability vs dry-only option | Site / Track D | **OPEN — failed A1.6 check** |
| 3 | Line impedances 18× understated | A2.2 → A2.3 | **A2.2 PART CLOSED 2026-09-08** — real values produced in `A2_2_unit_substation.md` §3: **`L_GPU` r=0.0180 x=0.1230 (×21 understated)**, `L_Cool` r=0.1961 x=1.3497 (×135), `L_BOP` r=9.197 x=64.36. **A2.3 APPLIES them** — deliberately not patched into the model, so the change lands with the fault study in one pass. A2.3 also inherits two modelling decisions this exposed: **bus 7 is an artefact** (A1.4 puts the switches inside the halls, so network load is already behind the hall transformers) and **`L_BOP` at 64 pu can ill-condition the power flow**. |
| 4 | `RECTIFIER_EFF` plane, 415 VAC vs 800 VDC | A2.4 | **CLOSED 2026-09-09** — decision A2.4-a: **480 VAC**, 3000 kVA unit substations, **96 campus-wide**, `RECTIFIER_EFF` stays **1.000**. A2.4 computed the LV fault duty rather than inheriting A2.3's assertion and found that **480 V buys either the cheaper breaker class or the smaller unit count, not both**: 415 V/3000 kVA = 67.9 kA worst case (needs 85 kA); 480 V/3000 kVA = **58.7 kA** (clears 65 kA, 96 units, 2.00 pods/unit); 480 V/3750 kVA = 73.0 kA (back to 85 kA, 80 units, **2.44 pods/unit — the same rounding artefact that killed 2500 kVA**). So A2.2-a is **amended, not overturned** — same rating, same count, same pod mapping, new voltage. The 80-unit option is ~$2–3 M cheaper net and is rejected anyway; that cost is recorded. 800 VDC rejected on **readiness, not efficiency** (it would have been ~0.985 = 3.25 MW, inside the loss model's own uncertainty). Bonus to A2.5: rack whip current 198 A → **171 A**, 14 % less copper. See `A2_4_ups_topology.md`. |
| 5 | Power-shelf redundancy topology | A2.4 | **CLOSED 2026-09-09** — decision A2.4-c: **5 working + 3 redundant (N+3)**, sized on the 155 kW peak. **The vendor documents were never in conflict.** 4+4 is arithmetically impossible for a GB300 — 132 kW of working capacity cannot carry a 142 kW rack — so Supermicro's "132 kW" is not a shelf-capacity statement about this rack at all; **132 kW is the published GB200 NVL72 rack rating**. Two documents, two different racks, a generation mixup. Consequence: **rack-level power redundancy is already better than 2N**, so no UPS is needed for shelf failure — only for upstream events, which is what drove A2.4-b. |
| 6 | 25 MW hall as the substation block | A2.2 | **CLOSED 2026-09-08** — confirmed, and it subdivides cleanly: 3000 kVA per **2 pods (16 racks)**, 11 working + 1 standby per hall, 96 campus-wide. A1.3's τ = 130 s needs no re-check. |

**Re-run `pue_wue_check.py` after items 1 and 2 are resolved.** — *Item 1 is now
closed as OUTDOOR, under which `pue_wue_check.py` does NOT need re-running. It
does if the ambient derate forces a hybrid conditioned enclosure, or if the
decision is revisited.* It is written to
import `cooling_ratio_model`, so it will pick up any change to the cooling
derivation automatically. That is the regression test for this file.

---

## Status after A2.4 (2026-09-09)

**All A2-owned inherited items are closed.** Items 1, 3, 4, 5 and 6 are resolved; **item 2 (water availability vs dry-only) is the only one still open**, and it belongs to site selection and Track D, not to Track A Phase 2.

One thing A2.4 produced that does not fit this table and must not be lost: **Track C's storage is not backing up the IT load.** It sits in parallel at bus 5 and cannot decouple anything. It backs up the *island* — frequency response and the UFLS-S1 margin (A4.5: a bandwidth problem, not a MW problem), SMR load-following against the A4.1 swing, and voltage support. **It should be sized on ROCOF, swing rate and controller bandwidth, and must not carry a UPS autonomy requirement.** Carry this into the Track C scope note before W5.
