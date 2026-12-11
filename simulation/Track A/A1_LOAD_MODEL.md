# Load Model — SMR-Powered AI Data Center

**Track A · Deliverable A1 · consolidated reference**
**Revision:** 1.0 · **Date:** 2026-09-03 · **Status:** frozen candidate for the W5 gate (2026-09-21)
**Supersedes:** the eight undocumented constants inherited from v10

This document is the **single citable reference** for what the 250 MW is made of
and how fast each piece moves. The five task documents (`A1_1_A1_2…`,
`A1_3…`, `A1_4…`, `A1_5…`, `A1_6…`) remain as the derivations; this is the
summary a reviewer should be handed first.

---

## 1. What changed and why it mattered

Before this work, the load model was eight numbers at the top of
`smr_bess_sim_v10.py` with no derivation, no citation and no rack basis. Every
dynamic result in the v12 sweep — the 567-run verdict split, the S7 nadirs, both
UFLS block sizes, the 0.70 pu GPU undervoltage trip — inherited them.

**Seven of the eight were wrong.** Two by more than an order of magnitude. One
was double-counting. One was right in magnitude but attached to the wrong
physics. The facility they described was 25% larger than the campus nameplate
the project has quoted in every document, and nobody had noticed because no one
had built the model that forces the two to meet.

| Constant | Was | Now | Error |
|---|---:|---:|---|
| `COOLING_RATIO_BASE` | 0.38 | **0.10** | air-cooled value in a liquid-cooled design |
| `COOLING_RATIO_PEAK` | 0.42 | **0.11** | same, and unreferenced in the codebase |
| `COOLING_LAG_TAU_S` | 240.0 | **130.0** | ~2× too slow |
| `COOLING_MIN_MW` | 12.0 | **1.0** | a plant that cannot turn down |
| `RECTIFIER_EFF` | 0.97 | **1.0** | double-counted the in-rack chain |
| `NETWORK_BASE_MW` | 18.0 | **16.5** | close — the least wrong |
| `NETWORK_GPU_FRAC` | 0.03 | **0.003** | ~11× too large |
| `FACILITY_BOP_MW` | 6.0 | **0.3** | ~21× too large as defined |
| `COOLING_CRITICAL_MW` | — | **7.9** | new; C3 needs it |

---

## 2. Boundary conventions

Getting these wrong is what produced two of the eight errors, so they are stated
before any number.

**P_IT is measured at the rack PDU input.** AC, upstream of the power shelves.
Every vendor rack figure is quoted at that plane, so **all in-rack conversion
loss is inside P_IT, not applied to it.** This is why `RECTIFIER_EFF = 1.0`.

**The network tier is out-of-rack only.** In-rack NVLink switch trays,
ConnectX-8 mezzanines, BlueField DPUs and in-rack NVMe are inside the 142 kW
rack figure. Scale-out switch chassis, all scale-out optics (including the
NIC-side end, since the mezzanine figure excludes pluggables), front-end network
and storage arrays are the network tier.

**PUE uses total IT** — compute + network + storage, per ISO/IEC 30134-2. Using
the GPU tier alone reports 1.205 instead of 1.113 and makes a good design read
as mediocre.

**Server internal fans and in-rack PSU losses are IT, not cooling.**

---

## 3. The reference rack and the campus

**Reference platform:** NVIDIA GB300 NVL72 at **142 kW** at the PDU — a
published reference-architecture figure, not a round number. The design is
parameterized on **kW/rack**, not on this platform.

| Rack line item | kW | % |
|---|---:|---:|
| 72 × B300 @ 1400 W | 100.80 | 80.7 |
| 36 × Grace @ 250 W | 9.00 | 7.2 |
| 9 NVLink switch trays *(closed against the published total)* | 8.70 | 7.0 |
| NICs, DPUs, storage, OOB | 6.43 | 5.1 |
| Board VR loss, tray fans, PSU loss | 17.07 | — |
| **Rack PDU input** | **142.00** | |

**The GPUs are 80.7% of rack power.** Everything else — CPUs, the entire NVLink
fabric, all networking, all storage, all conversion loss, all fans — is 19.3%.

| Level | Count | Power |
|---|---|---:|
| Pod | 8 racks (one 1.3 MW in-row CDU) | 1.136 MW |
| Hall | 22 pods = 176 racks | 24.99 MW ← **one electrical block** |
| **Campus** | **8 halls = 1,408 racks** | **199.9 MW IT** |
| | 101,376 GPUs, 50,688 Grace CPUs | GPU silicon alone 141.9 MW |

### Diversity runs backwards for AI

An enterprise data center applies a diversity factor of 0.7–0.85 *below*
nameplate. Collective operations phase-lock an AI cluster — published behaviour
shows tens of thousands of GPUs changing power together, Meta's 24k-H100 LLaMa 3
run swinging tens of MW, and AI-training volatility roughly 15× a cloud site.

**Diversity factor = 1.00, plus a 1.09 peaking factor _above_ nameplate.**
Enterprise 0.80 would have undersized the IT tier by **40 MW**.

---

## 4. The tier model — what ANDES consumes

| Tier | MW | Character |
|---|---:|---|
| **T1** IT at the rack PDU | 199.9 | **FAST** — 0.5–1.5 Hz, ±30% |
| **T2** Cooling | 21.6 | **SLOW**, τ = 130 s; floor 1.0 MW; **7.9 MW non-sheddable** |
| **T3** Network + storage | 16.5 | **FLAT** — only ~0.5 MW of ASIC swing |
| **T4** Facility BOP | 0.3 | **FLAT** |
| **T5** Distribution losses | 3.6 | **FAST** — belongs in the network, not here |
| **Facility total** | **241.9** | |

| | MW | % |
|---|---:|---:|
| **Fast-slewing** | 203.5 | **84.1** |
| Lagged | 21.6 | 8.9 |
| Flat | 16.8 | 6.9 |

**The fast fraction rose from 66.0% to 84.1%.** A liquid-cooled facility has
almost no thermal flywheel. Every S1–S7 step is a larger fraction of the island
than the v12 sweep assumed, so the corrected model makes the dynamics **harder**,
not easier.

### IT load states

| State | MW | % |
|---|---:|---:|
| Full training | 199.9 | 100 |
| Writing a checkpoint | 58.7 | 29 |
| Racks de-energised | 0.31 | 0.2 |

---

## 5. Verification (A1.6) — 7 of 9 checks pass

| | Design day | Annual |
|---|---:|---:|
| PUE | **1.113** | **1.079** |
| Cooling partial PUE | 0.095 | 0.062 |
| WUE | — | **0.240 L/kWh** |

PUE lands inside the published direct-to-chip band (El Capitan 1.08, Azure HBv4
1.11, DOE "better" 1.1). The old constants gave **1.356 — an air-cooled PUE**.
That conclusion was reached twice, independently: once from the cooling
derivation and once from the facility-level check.

**Two checks failed. Both are electrical-design decisions, not load-model
defects, and both are carried forward in
`A2_INHERITED_FROM_TRACK_A1.md`:**

1. **Electrical-room heat (3.6 MW) is uncounted** — ~17% of the cooling tier,
   depending on an indoor/outdoor substation decision that A2.2 owns.
2. **313 acre-ft/yr of water is a permitting item**, not a rounding error. A
   priced 7.3 MW dry-only option exists at $6.99/m³ of avoided water.

---

## 6. The critical-load curve (A1.5) — what C3 needs

Critical load is a **decreasing staircase**, not a scalar. The deliverable is an
energy integral, not "hours at a constant MW".

| Phase | Duration | Total MW | MWh |
|---|---:|---:|---:|
| 0 Checkpoint | 240 s | 90.8 | 6.06 |
| 1 GPU shutdown | 120 s | 21.1 | 0.70 |
| 2 Thermal decay (fabric held) | 1200 s | 19.2 | 6.40 |
| **Energy to a safe state** | | | **13.2 MWh** |

Shedding the fabric after the checkpoint instead gives **8.3 MWh** and a 3.7 MW
hold rate.

**Energy is not the binding constraint** — 13.2 MWh is ~7% of a 200 MWh fleet.
What binds is **power in the first seconds** and **the hold decision**.

**Decision A1.5-a (2026-09-03): size on the held-fabric 18.4 MW hold rate;
leave the operating strategy uncommitted.** Designing high and operating low is
safe; the reverse leaves the fleet short.

### The step the ride-through creates

Starting an emergency checkpoint drops IT by **141.2 MW in seconds — 58% of
facility load**, larger than any disturbance in S1–S7. It is a **load
rejection**, so frequency goes **up**, on an island already carrying latched
UFLS shed. **Nothing in the scenario set exercises this, and the over-frequency
overshoot may bind harder than the initial nadir.**

---

## 7. Sensitivity — what actually moves the answer

| Variable | Effect | Class |
|---|---|---|
| **Chiller duty share** | cooling ratio 0.055 → 0.135 | **a design decision, not an error bar** |
| **Optics: LPO vs DSP** | **4.87 MW** | **open decision A1.4-b** |
| Fabric hold vs shed | 3.7 vs 18.4 MW hold | resolved: size at 18.4 |
| Checkpoint architecture | halves the shutdown energy | **open decision A1.5-b** |
| Dry-only vs adiabatic | +7.3 MW, −386,513 m³/yr | site selection |
| Dry-cooler coil Δp | ratio ±0.022 | genuine uncertainty |
| Liquid capture fraction `f_liq` | ratio ±0.004 | **negligible — do not spend hours here** |

The pattern worth noting: **the largest movers are decisions, not
uncertainties.** Precision in this model is bought by deciding things, not by
measuring them more carefully.

---

## 8. Design Decision Log — status

| ID | Decision | Status |
|---|---|---|
| A1.1-a | GB300 NVL72 at 142 kW as reference rack | **Closed** |
| A1.1-b | IT tier at the rack PDU; `RECTIFIER_EFF = 1.0` | **Closed**, pending A2.4 |
| A1.2-a | Diversity 1.00 with 1.09 peaking factor | **Closed** |
| A1.3-a | W45 warm water, adiabatic dry coolers, trim chiller | **Closed** |
| A1.4-a | 3-tier non-blocking fat tree at radix 144 | **Closed** |
| **A1.4-b** | **LPO vs DSP optics — 4.87 MW** | **OPEN — before the freeze** |
| A1.4-c | Split BOP from distribution losses | **Closed** |
| **A1.5-a** | Size on the 18.4 MW held-fabric hold rate | **Closed 2026-09-03** |
| **A1.5-b** | **Durable vs flash checkpoint** | **OPEN — before C3** |
| A1.5-c | Cooling referenced to IT + network | **Closed** (see §10) |

---

## 9. Evidence classes

Nothing in this model is presented as measured that is not.

**Known fact / vendor-published:** B300 TDP 1400 W · 72 GPUs, 36 Grace per NVL72
· rack 142 kW · 8 shelves × 33 kW · Quantum-X800 radix 144 · Grace Superchip
500 W for two dies · BlueField-3 max 150 W · ASHRAE W-class temperatures · 800G
OSFP DR8 14–16 W, LPO 6–8 W.

**Industry practice:** CDU pressure differential 350–500 kPa · PSU 0.965
Titanium-class · chiller kW/ton · DOE fan and plant benchmarks · checkpoint
14 bytes/parameter · median checkpoint 3.6 min.

**Derived:** Grace 250 W per single-die module · NVLink tray 0.97 kW (closed
against the rack total) · every pump and fan power · τ = 130 s · the tier split.

**Engineering assumption (flagged, with sensitivity):** `f_liq` 0.85 · chiller
duty 0.30 design / 0.05 annual · adiabatic hours 0.15 · switch chassis 1.5 kW ·
storage 1 PB hot per 1,000 GPUs · GPU 15% of TDP in I/O wait · checkpoint 240 s.

---

## 10. Known residuals at Rev 1.0

1. **Cooling is still referenced to GPU load alone in code.** A1.5 established
   it should track IT + network — the ~16.5 MW of switches are in the halls and
   are air-cooled. Worth **1.6 MW (0.7% of facility)**. Fixing it requires
   plumbing the network tier into `CoolingLag`, not a constant change.
   **Deliberately deferred to v13**, where `CoolingLag` is already being opened
   for the two-lag split. Folding it into the constant instead was rejected —
   hiding physics in a constant is the exact practice this track exists to undo.
2. **`COOLING_RATIO_PEAK` is unreferenced anywhere in the codebase.** Updated for
   consistency; consider deleting it.
3. **The bin-hours weather analysis (~3 h) now closes three assumptions at
   once** — design chiller duty, annual chiller duty, adiabatic hours. It has
   gone from optional to clearly worth doing.
4. **Six items are carried to A2** — see `A2_INHERITED_FROM_TRACK_A1.md`.

---

## 11. What this predicts will break

Both UFLS stages are percentages of total facility load, and total load fell
74.9 MW.

| | Old | New | Δ |
|---|---:|---:|---:|
| Facility total | 312.2 | 237.3 | −74.9 MW |
| UFLS S1 block (10%) | 31.2 | 23.7 | −7.5 MW |
| UFLS S2 block (15%) | 46.8 | 35.6 | −11.2 MW |
| Fast fraction | 0.660 | 0.842 | +18 pts |

**Stage 1 now sheds 23.7 MW instead of 31.2 MW against a larger fast-slewing
disturbance.** The v12 finding that "a single 25 MW S1 shed arrests everything"
was established under the old constants and **cannot be assumed to survive** —
NuScale's fast-out margin to UFLS S2 was already only 15 mHz.

**A1.8 exists to measure this before the freeze, not after.** Run
`run_v12_regression.py` (8 checks) plus a 3–5 case ANDES spot batch, and record
the deltas. **Do not regenerate the 38 MB dashboard until after the W5 freeze** —
one re-run, not two.

---

## Files

| File | Role |
|---|---|
| `A1_LOAD_MODEL.md` | **this document** — the citable reference |
| `A2_INHERITED_FROM_TRACK_A1.md` | six items A2 must close, incl. the 2 failed checks |
| `A1_1_A1_2_rack_and_campus.md` / `rack_campus_model.py` | rack budget, campus scaling |
| `A1_3_cooling_load_derivation.md` / `cooling_ratio_model.py` | cooling constants |
| `A1_4_network_and_bop.md` / `network_bop_model.py` | fabric, storage, BOP |
| `A1_5_tiers_and_critical_load.md` / `tier_collapse_model.py` | tiers, critical-load curve |
| `A1_6_pue_wue_verification.md` / `pue_wue_check.py` | verification, PUE/WUE |
| `../Current V12/smr_bess_sim_v10.py.bak_A1_7_20260903` | pre-patch backup |

All models are pure-stdlib Python and reproduce every number in this document.
`pue_wue_check.py` imports `cooling_ratio_model`, so the verification moves
automatically if the cooling derivation changes.
